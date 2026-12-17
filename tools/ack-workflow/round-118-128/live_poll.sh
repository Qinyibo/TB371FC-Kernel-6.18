#!/system/bin/sh
echo "up=$(cat /proc/uptime | cut -d' ' -f1) bc=$(getprop sys.boot_completed) zy=$(pidof zygote64) ss=$(pidof system_server) sf=$(pidof surfaceflinger) ba=$(getprop init.svc.bootanim)"
