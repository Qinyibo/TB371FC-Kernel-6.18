#!/bin/bash
# Extract init service definitions and VINTF declarations from the read-only
# vendor tree. Read-only: never writes to the tree. Output is TSV on stdout.
#
# Usage: bash hal-inventory-extract.sh <vendor-tree-root>
set -euo pipefail

ROOT="${1:?usage: hal-inventory-extract.sh <vendor-tree-root>}"
cd "$ROOT"

echo "### SECTION services"
printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
  rc_file service binary class user group oneshot disabled extra

for f in etc/init/*.rc etc/init/hw/*.rc; do
  [ -f "$f" ] || continue
  awk -v F="$f" '
    function trim(s) { gsub(/^[ \t]+|[ \t]+$/, "", s); return s }
    /^service[ \t]+/ {
      if (name != "") emit()
      name=$2; binary=$3; cls=""; user=""; group=""; one=""; dis=""; extra=""; inblock=1
      next
    }
    /^[^ \t#]/ { if (name != "" && $0 !~ /^service[ \t]/) { emit(); name="" } }
    inblock && /^[ \t]+class[ \t]+/  { cls=trim($0); sub(/^class[ \t]+/,"",cls); next }
    inblock && /^[ \t]+user[ \t]+/   { user=$2; next }
    inblock && /^[ \t]+group[ \t]+/  { group=trim($0); sub(/^group[ \t]+/,"",group); next }
    inblock && /^[ \t]+oneshot/      { one="oneshot"; next }
    inblock && /^[ \t]+disabled/     { dis="disabled"; next }
    inblock && /^[ \t]+(onrestart|capabilities|ioprio|task_profiles|socket|writepid|seclabel|updatable|interface|override|setenv|rlimit|priority|shutdown|file|keycodes|reboot_on_failure|timeout_period|sigterm|integrity|experimental|namespace|memory_pressure)/ {
      x=trim($0); extra = (extra=="" ? x : extra "; " x); next
    }
    function emit() {
      if (name != "") printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", F, name, binary, cls, user, group, one, dis, extra
      name=""; binary=""; cls=""; user=""; group=""; one=""; dis=""; extra=""; inblock=0
    }
    END { if (name != "") emit() }
  ' "$f"
done

echo
echo "### SECTION vintf-main-manifest"
python3 - <<'PY'
import re, xml.etree.ElementTree as ET
p='etc/vintf/manifest.xml'
try:
    t=ET.parse(p); r=t.getroot()
except Exception as e:
    print("parse-error\t%s" % e); raise SystemExit
ns=''
for hal in r.iter():
    tag=hal.tag.split('}')[-1]
    if tag=='hal':
        fmt=(hal.findtext('{*}format') or '').strip()
        name=(hal.findtext('{*}name') or '').strip()
        vers=[ (v.text or '').strip() for v in hal.findall('{*}version') ]
        for ver in vers:
            print("manifest.xml\t%s\t%s\t%s" % (fmt, name, ver))
        for iface in hal.findall('{*}interface'):
            iname=(iface.findtext('{*}name') or '').strip()
            insts=[ (i.text or '').strip() for i in iface.findall('{*}instance') ]
            print("manifest.xml\t%s\t%s\t%s\t%s" % (fmt, name, iname, ",".join(insts)))
PY

echo
echo "### SECTION vintf-fragment-manifests"
for f in etc/vintf/manifest/*.xml; do
  [ -f "$f" ] || continue
  python3 - "$f" <<'PY'
import sys, xml.etree.ElementTree as ET
p=sys.argv[1]
try:
    r=ET.parse(p).getroot()
except Exception as e:
    print("%s\tparse-error\t%s" % (p, e)); raise SystemExit
for hal in r.iter():
    if hal.tag.split('}')[-1] != 'hal':
        continue
    fmt=(hal.findtext('{*}format') or '').strip()
    name=(hal.findtext('{*}name') or '').strip()
    for ver in hal.findall('{*}version'):
        print("%s\t%s\t%s\t%s" % (p, fmt, name, (ver.text or '').strip()))
    for iface in hal.findall('{*}interface'):
        iname=(iface.findtext('{*}name') or '').strip()
        insts=[ (i.text or '').strip() for i in iface.findall('{*}instance') ]
        print("%s\t%s\t%s\t%s\t%s" % (p, fmt, name, iname, ",".join(insts)))
PY
done

echo
echo "### SECTION vintf-package"
python3 - <<'PY'
import xml.etree.ElementTree as ET
for p in ('etc/vintf/manifest.xml',):
    r=ET.parse(p).getroot()
    for el in r.iter():
        if el.tag.split('}')[-1]=='kernel':
            print("kernel-version\t%s" % (el.get('version') or ''))
        if el.tag.split('}')[-1]=='sepolicy':
            print("sepolicy-version\t%s" % (el.get('version') or ''))
PY

echo
echo "### SECTION hw-modules"
for d in lib/hw lib64/hw; do
  [ -d "$d" ] || continue
  for f in "$d"/*.so; do
    [ -f "$f" ] || continue
    printf '%s\t%s\n' "$d" "$(basename "$f" .so)"
  done
done

echo
echo "### SECTION apex"
ls apex 2>/dev/null || true
