#!/usr/bin/env python3
"""Fill missing trees in an isolated Soong workspace using a resolved Repo manifest."""

import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET


def safe_path(root, relative):
    result = root / relative
    if not result.resolve().is_relative_to(root):
        raise ValueError(f"path escapes workspace: {relative}")
    return result


def run_git(args, log):
    return subprocess.run(
        ["git", "-c", "http.version=HTTP/1.1", "-c", "http.lowSpeedLimit=1024",
         "-c", "http.lowSpeedTime=90", *args],
        check=True, text=True, stdout=subprocess.PIPE, stderr=log,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    ).stdout.strip()


def resolve_revision(revision, url, github_repo, cutoff, log):
    if re.fullmatch(r"[0-9a-f]{40}", revision):
        return revision, None
    if not revision.startswith("refs/"):
        revision = "refs/heads/" + revision
    branch = revision.removeprefix("refs/heads/").removeprefix("refs/tags/")
    if cutoff and github_repo and revision.startswith("refs/heads/"):
        query = urlencode({"sha": branch, "until": cutoff, "per_page": 1})
        with urlopen(f"https://api.github.com/repos/{github_repo}/commits?{query}", timeout=25) as response:
            commits = json.load(response)
        if not commits:
            raise ValueError(f"{revision} has no commit by {cutoff} on {url}")
        return commits[0]["sha"], None

    refs = dict(
        line.split()[::-1] for line in
        run_git(["ls-remote", "--exit-code", url, revision, revision + "^{}"], log).splitlines()
    )
    expected = refs.get(revision + "^{}", refs.get(revision))
    if not expected:
        raise ValueError(f"{revision} missing on {url}")
    return expected, branch


def checkout(root, logs, relative, project, defaults, remotes, settings):
    destination = safe_path(root, relative)
    remote = remotes[project.get("remote", defaults["remote"])]
    revision = project.get("revision", remote.get("revision", defaults["revision"]))
    name = project.attrib["name"]
    github_repo = None
    if remote["name"] == "aosp":
        if settings.aosp_mirror:
            url = settings.aosp_mirror.rstrip("/") + "/" + name
        else:
            github_repo = "msft-mirror-aosp/" + name.replace("/", ".")
            url = "https://github.com/" + github_repo
    elif remote["fetch"] == "https://github.com/":
        github_repo = name
        if settings.lineage_mirror and name.startswith("LineageOS/"):
            url = settings.lineage_mirror.rstrip("/") + "/" + name
        else:
            url = remote["fetch"] + name
    else:
        raise ValueError(f"{relative}: unsupported mirror for {remote['name']}")

    with (logs / (relative.replace("/", ".") + ".log")).open("w") as log:
        if destination.exists():
            checkout_root = run_git(["-C", str(destination), "rev-parse", "--show-toplevel"], log)
            if Path(checkout_root) != destination:
                raise ValueError(f"{relative}: existing directory is not a checkout")
            actual = run_git(["-C", str(destination), "rev-parse", "HEAD"], log)
        else:
            expected, branch = resolve_revision(revision, url, github_repo, settings.branch_cutoff, log)
            with tempfile.TemporaryDirectory(prefix="checkout-", dir=root.parent) as temporary:
                stage = Path(temporary) / "source"
                if branch:
                    run_git(["clone", "--depth=1", "--single-branch", "--branch", branch, url, str(stage)], log)
                else:
                    run_git(["init", str(stage)], log)
                    run_git(["-C", str(stage), "remote", "add", "origin", url], log)
                    run_git(["-C", str(stage), "fetch", "--depth=1", "origin", expected], log)
                    run_git(["-C", str(stage), "checkout", "--detach", expected], log)
                actual = run_git(["-C", str(stage), "rev-parse", "HEAD"], log)
                if actual != expected:
                    raise ValueError(f"{relative}: expected {expected}, checked out {actual}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                stage.rename(destination)

    for entry in project:
        if entry.tag != "linkfile":
            continue
        source = safe_path(destination, entry.attrib["src"])
        link = safe_path(root, entry.attrib["dest"])
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            link.symlink_to(os.path.relpath(source, link.parent))
        except FileExistsError:
            if not link.is_symlink() or link.resolve() != source.resolve():
                raise
    return relative, actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("manifest", type=Path, help="merged XML from repo manifest -o")
    parser.add_argument("projects", type=Path, help="one missing checkout path per line")
    parser.add_argument("logs", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--branch-cutoff", help="UTC timestamp for resolving new GitHub branch checkouts")
    parser.add_argument("--aosp-mirror", help="HTTPS mirror root for Android Git repositories")
    parser.add_argument("--lineage-mirror", help="HTTPS mirror root for LineageOS Git repositories")
    args = parser.parse_args()
    root = args.workspace.resolve(strict=True)
    manifest = ET.parse(args.manifest).getroot()
    defaults = manifest.find("default").attrib
    remotes = {entry.attrib["name"]: entry.attrib for entry in manifest.findall("remote")}
    projects = {entry.get("path", entry.attrib["name"]): entry for entry in manifest.findall("project")}
    selection = list(dict.fromkeys(line.strip() for line in args.projects.read_text().splitlines() if line.strip()))
    args.logs.mkdir(parents=True, exist_ok=True)
    failed = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as executor:
        work = {
            executor.submit(checkout, root, args.logs, path, projects[path], defaults, remotes, args): path
            for path in selection
        }
        for result in concurrent.futures.as_completed(work):
            try:
                path, sha = result.result()
                print(f"{sha} {path}", flush=True)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                print(f"FAILED {work[result]}: {error}", flush=True)
                failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
