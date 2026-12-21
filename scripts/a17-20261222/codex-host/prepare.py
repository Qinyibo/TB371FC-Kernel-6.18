from pathlib import Path
w=Path(__file__).resolve().parent
r=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'turnip'
def write(n,data):
    (w/n).write_text(data,encoding='utf-8',newline='\n')
write("enter.sh",(r/"enter.sh").read_text().replace('$W/../turnip/inside.sh','$W/inside.sh'))
b=(r/'base-inside.sh').read_text()
b=b[:b.index('revert_tu=0')]+'''board=device/lenovo/tb371fc/device.mk
check_mk() {
  echo "5f8b4a2f6cf17ae4b493f1db678e7c91d3c131262ceeef71694007149a908601  $board" |sha256sum -c -
}
check_mk
applied=0
fix_mk=0
apply_tu() {
  sed -i 's/^    vulkan[.]freedreno:64 /    vulkan.freedreno /' "$board"
  fix_mk=1
  grep -F 'vulkan.freedreno ' "$board"
  if [ "$1" != base ];then
    (cd external/mesa3d; git apply --check /input/driver.patch; git apply /input/driver.patch)
    applied=1
  fi
}
undo_tu() {
  if [ "$applied" = 1 ];then
    (cd external/mesa3d; git apply --reverse /input/driver.patch) || return 51
  fi
  if [ "$fix_mk" = 1 ];then
    sed -i 's/^    vulkan[.]freedreno /    vulkan.freedreno:64 /' "$board"
  fi
  check_mk && verify_mesa && echo "TU_RESTORED=1"
}
'''+b[b.index('    part='):]
b=b.replace('-j4 vulkan.freedreno','-j4 "$part/vendor/lib64/hw/vulkan.freedreno.so"')
write("inside.sh",b)
if not (w/'driver.patch').exists():write('driver.patch','')
