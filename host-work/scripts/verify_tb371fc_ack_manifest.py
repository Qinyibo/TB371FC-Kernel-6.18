from pathlib import Path
import re
import subprocess
import sys
import tempfile


work = Path(__file__).parent
repo_source = work / 'ack-build-prep/git-repo-check'
manifest = work / 'TB371FC-Kernel-Evolution/manifests/android16-6.12.lock.xml'
sys.path.insert(0, str(repo_source))
from manifest_xml import RepoClient


with tempfile.TemporaryDirectory(prefix='tb371fc-ack-manifest-') as root:
    repodir = Path(root) / '.repo'
    repodir.mkdir()
    checkout = repodir / 'manifests'
    gitdir = repodir / 'manifests.git'
    subprocess.run(['git', 'init', '-q', '--initial-branch=default', '--separate-git-dir', gitdir, checkout], check=True)
    subprocess.run(['git', '-C', checkout, 'config', 'remote.origin.url',
                    'https://android.googlesource.com/kernel/manifest'], check=True)
    subprocess.run(['git', '-C', checkout, '-c', 'user.name=Manifest check', '-c',
                    'user.email=<EMAIL>', 'commit', '-q', '--allow-empty', '-m', 'Local fixture'],
                   check=True)
    client = RepoClient(str(repodir), manifest_file=str(manifest))
    projects = {p.relpath: p for p in client.projects}
    assert len(projects) == 50
    for project in projects.values():
        assert re.fullmatch(r'[0-9a-f]{40}', project.revisionExpr), project.relpath
        assert project.remote.url.startswith('https://android.googlesource.com/')
        assert project.upstream.startswith('refs/heads/')
    assert projects['common'].revisionExpr == '14d40582269013a9bc6df12b2479da18f27e3d33'
    assert projects['build/kernel'].revisionExpr == '8eaf234d68766e91ec331a09ef35eece009a3657'
    assert any(link.dest == 'tools/bazel' for link in projects['build/kernel'].linkfiles)
    print('PASS: official Repo parsed all 50 locked projects and the tools/bazel linkfile')
