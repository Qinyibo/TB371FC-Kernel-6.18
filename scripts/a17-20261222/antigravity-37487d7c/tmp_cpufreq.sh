S=/root/ack-net.A9YKhA/build/src
echo "=== 1. qcom-cpufreq-hw.c 1-220 ==="
sed -n '1,180p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 2. qcom-cpufreq-hw.c 520-635 ==="
sed -n '520,635p' "$S/drivers/cpufreq/qcom-cpufreq-hw.c"
echo "=== 3. osm-l3.c ==="
sed -n '1,150p' "$S/drivers/interconnect/qcom/osm-l3.c"