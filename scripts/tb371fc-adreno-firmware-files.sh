# Sourced by the host packers. Paths in the gen_init_cpio list are relative
# to the staging directory, which must be the current working directory.
stage_adreno_firmware()
{
    local firmware=$1 manifest=$2 file
    cp -- "$firmware/"{a650_gmu.bin,a650_sqe.fw,a650_zap.mdt,a650_zap.b00,a650_zap.b01,a650_zap.b02} .
    sha256sum -c "$manifest"
    cat >> files <<'EOF'
dir /lib 0755 0 0
dir /lib/firmware 0755 0 0
dir /lib/firmware/qcom 0755 0 0
dir /lib/firmware/qcom/sm8250 0755 0 0
dir /lib/firmware/qcom/sm8250/lenovo 0755 0 0
dir /lib/firmware/qcom/sm8250/lenovo/tb371fc 0755 0 0
EOF
    for file in a650_gmu.bin a650_sqe.fw; do
        printf 'file /lib/firmware/qcom/%s %s 0444 0 0\n' "$file" "$file" >> files
    done
    for file in a650_zap.mdt a650_zap.b00 a650_zap.b01 a650_zap.b02; do
        printf 'file /lib/firmware/qcom/sm8250/lenovo/tb371fc/%s %s 0444 0 0\n' "$file" "$file" >> files
    done
}
