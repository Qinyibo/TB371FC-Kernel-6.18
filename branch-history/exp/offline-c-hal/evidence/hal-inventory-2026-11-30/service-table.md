| tier | service | class | rc | binary | VINTF interface | why |
| --- | --- | --- | --- | --- | --- | --- |
| T0 | `health-hal-2-1` | hal charger | etc/init/android.hardware.health@2.1-service.rc | `/vendor/bin/hw/android.hardware.health@2.1-service` | - | IHealth; BatteryService/HealthService wait on it at boot |
| T0 | `vendor.audio-hal` | hal | etc/init/android.hardware.audio.service.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/hw/android.hardware.audio.service` | - | IDevicesFactory; StartAudioService blocks system_server on IAudioPolicyService |
| T0 | `vendor.boot-hal-1-1` | early_hal | etc/init/android.hardware.boot@1.1-service.rc | `/vendor/bin/hw/android.hardware.boot@1.1-service` | interface android.hardware.boot@1.0::IBootControl default; interface android.hardware.boot@1.1::IBootControl default | IBootControl; update_verifier blocks zygote until boot_control answers |
| T0 | `vendor.graphics.allocator` | hal animation | etc/init/allocator.minigbm.rc | `/vendor/bin/hw/android.hardware.graphics.allocator-service.minigbm` | interface aidl android.hardware.graphics.allocator.IAllocator/default | IAllocator (minigbm); every SurfaceFlinger buffer comes from it |
| T0 | `vendor.hwcomposer-3` | hal animation | etc/init/hwc3-drm.rc | `/vendor/bin/hw/android.hardware.composer.hwc3-service.drm` | interface aidl android.hardware.graphics.composer3.IComposer/default | IComposer AIDL v4; SurfaceFlinger cannot compose without it |
| T0 | `vendor.keymint-default` | early_hal | etc/init/android.hardware.security.keymint-service.rc | `/vendor/bin/hw/android.hardware.security.keymint-service` | - | IKeyMintDevice; earlyBootEnded gate, keystore-backed system services |
| T0 | `vendor.light-qti` | hal | etc/init/android.hardware.lights-qti.rc | `/vendor/bin/hw/android.hardware.lights-service.qti` | - | ILights; system_server PhotonicModulator throws FATAL when /sys/class/backlight is unreachable |
| T0 | `vendor.pd_mapper` | core | etc/init/hw/init.target.rc | `/vendor/bin/pd-mapper` | - | PD map for ADSP/CDSP protection domains |
| T0 | `vendor.per_mgr` | core | etc/init/hw/init.target.rc | `/vendor/bin/pm-service` | - | pm-service; protection-domain QMI broker used by audio/sensors/charging |
| T0 | `vendor.per_proxy` | core | etc/init/hw/init.target.rc | `/vendor/bin/pm-proxy` | - | pm-proxy; started by init when vendor.per_mgr reports running |
| T0 | `vendor.power` | hal | etc/init/android.hardware.power-service.rc | `/vendor/bin/hw/android.hardware.power-service` | - | IPower; PowerManagerService owns the boot phase clock |
| T0 | `vendor.qrtr-ns` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/qrtr-ns` | - | qrtr transport; pd-mapper/per_mgr/ADSP audio routing depend on it |
| T0 | `vndservicemanager` | core | etc/init/vndservicemanager.rc | `/vendor/bin/vndservicemanager` | - | vendor servicemanager; every vendor HIDL/AIDL registration goes through it |
| T1 | `android.thermal-hal` | hal | etc/init/android.hardware.thermal@2.0-service.qti.rc | `/vendor/bin/hw/android.hardware.thermal@2.0-service.qti` | interface android.hardware.thermal@1.0::IThermal default; interface android.hardware.thermal@2.0::IThermal default | IThermal; paired with thermal-engine, cheap |
| T1 | `charger` | charger | etc/init/hw/init.qcom.rc | `/system/bin/charger` | seclabel u:r:charger:s0 | charger class; boot-mode fallback path |
| T1 | `esepmdaemon` | core | etc/init/hw/init.qcom.rc | `/system/vendor/bin/esepmdaemon` | - | core; eSE power sequencing, paired with the nfc stack |
| T1 | `thermal-engine` | main | etc/init/init_thermal-engine.rc | `/vendor/bin/thermal-engine` | - | main; thermal mitigation, removing it risks silent throttling/shutdown |
| T1 | `vendor.adsprpcd` | main | etc/init/vendor.qti.adsprpc-service.rc | `/vendor/bin/adsprpcd` | - | ADSP RPC; audio/effect path may need it |
| T1 | `vendor.adsprpcd_audiopd` | main | etc/init/vendor.qti.adsprpc-service.rc | `/vendor/bin/adsprpcd` | - | ADSP audio PD; same binary, separate PD |
| T1 | `vendor.atrace-hal-1-0` | early_hal | etc/init/android.hardware.atrace@1.0-service.rc | `/vendor/bin/hw/android.hardware.atrace@1.0-service` | interface android.hardware.atrace@1.0::IAtraceDevice default | IAtraceDevice; trivial, only used when tracing |
| T1 | `vendor.cdsprpcd` | main | etc/init/vendor.qti.cdsprpc-service.rc | `/vendor/bin/cdsprpcd` | - | CDSP RPC; used by the camera/audio compute paths |
| T1 | `vendor.drm-clearkey-hal-1-3` | hal | etc/init/android.hardware.drm@1.3-service.clearkey.rc | `/vendor/bin/hw/android.hardware.drm@1.3-service.clearkey` | interface android.hardware.drm@1.0::ICryptoFactory clearkey; interface android.hardware.drm@1.0::IDrmFactory clearkey; interface android.hardware.drm@1.1::ICryptoFactory clearkey; interface android.hardware.drm@1.1::IDrmFactory clearkey; interface android.hardware.drm@1.2::ICryptoFactory clearkey; interface android.hardware.drm@1.2::IDrmFactory clearkey; interface android.hardware.drm@1.3::ICryptoFactory clearkey; interface android.hardware.drm@1.3::IDrmFactory clearkey | clear-key DRM; media stack baseline |
| T1 | `vendor.lowi` | core | etc/init/hw/init.target.rc | `/vendor/bin/sscrpcd` | - | core sscrpcd; shares the sensor lowi path |
| T1 | `vendor.memtrack-hal-1-0` | hal | etc/init/android.hardware.memtrack@1.0-service.rc | `/vendor/bin/hw/android.hardware.memtrack@1.0-service` | interface android.hardware.memtrack@1.0::IMemtrack default | IMemtrack; trivial, framework probes it once |
| T1 | `vendor.qti-chg-policy-sh` | core | etc/init/vendor.qti.hardware.charger_monitor@1.0-service.rc | `/vendor/bin/init.qti.chg_policy.sh` | - | core; charging policy script, disabled by default |
| T1 | `vendor.qti.hardware.display.allocator` | hal animation | etc/init/vendor.qti.hardware.display.allocator-service.rc | `/vendor/bin/hw/vendor.qti.hardware.display.allocator-service` | - | legacy QTI IAllocator; kept so the framework still finds an allocator if minigbm is deselected |
| T1 | `vendor.rmt_storage` | core | etc/init/vendor.qti.rmt_storage.rc | `/vendor/bin/rmt_storage` | - | core, shutdown critical: modem/NV storage hand-off |
| T1 | `vendor.sec_nvm` | core | etc/init/init.spdaemon_wait_spunvm.rc | `/vendor/bin/sec_nvm` | - | core; secure NV mirror, paired with spdaemon |
| T1 | `vendor.sensors` | early_hal | etc/init/vendor.sensors.sscrpcd.rc | `/vendor/bin/sscrpcd` | - | early_hal sscrpcd; started explicitly from init.target.rc on early-boot |
| T1 | `vendor.spdaemon` | core | etc/init/init.spdaemon_wait_spunvm.rc | `/vendor/bin/spdaemon` | - | core; secure processing daemon hand-off |
| T1 | `vendor.tftp_server` | core | etc/init/vendor.qti.tftp.rc | `/vendor/bin/tftp_server` | - | core; modem image transfer path, trivial footprint |
| T1 | `vendor.usb-hal-1-2` | hal | etc/init/android.hardware.usb@1.2-service-qti.rc | `/vendor/bin/hw/android.hardware.usb@1.2-service-qti` | - | IUsb; framework UsbService probes it during Phase 500 |
| T2 | `battery_monitor` | - | etc/init/hw/init.qcom.rc | `/system/bin/battery_monitor` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `bugreport` | main | etc/init/hw/init.qcom.rc | `/system/bin/dumpstate` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `camera_lenovo_service` | late_start | etc/init/hw/init.target.rc | `/vendor/bin/init.dtab.camera.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `chre` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/chre` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `cnss-daemon` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/cnss-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dcvs-sh` | late_start | etc/init/hw/init.target.rc | `/vendor/bin/init.qti.dcvs.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dhcpcd_bond0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_bt-pan` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_p2p` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_wigig0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `dhcpcd_wlan0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `diag_mdlog_start` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/diag_mdlog` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `diag_mdlog_stop` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/diag_mdlog` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `dpmQmiMgr` | main | etc/init/dpmQmiMgr.rc | `/system/vendor/bin/dpmQmiMgr` | interface com.qualcomm.qti.dpm.api@1.0::IdpmQmi dpmQmiService | peripheral daemon, no VINTF HAL declaration |
| T2 | `fastmmi` | - | etc/init/hw/init.qcom.factory.rc | `/system_ext/bin/mmi` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `feature_enabler_client` | late_start | etc/init/feature_enabler_client.rc | `/vendor/bin/feature_enabler_client` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fm_dl` | late_start | etc/init/init.qti.fm.rc | `/vendor/bin/init.qti.fm.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fstman` | main | etc/init/vendor.qti.hardware.fstman@1.0-service.rc | `/vendor/bin/fstman` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `fstman_wlan0` | main | etc/init/vendor.qti.hardware.fstman@1.0-service.rc | `/vendor/bin/fstman` | interface vendor.qti.hardware.fstman@1.0::IFstManager default | peripheral daemon, no VINTF HAL declaration |
| T2 | `hostapd` | main | etc/init/hostapd.android.rc | `/vendor/bin/hw/hostapd` | interface android.hardware.wifi.hostapd@1.0::IHostapd default; interface android.hardware.wifi.hostapd@1.1::IHostapd default; interface android.hardware.wifi.hostapd@1.2::IHostapd default; interface vendor.qti.hardware.wifi.hostapd@1.0::IHostapdVendor default; interface vendor.qti.hardware.wifi.hostapd@1.1::IHostapdVendor default; interface vendor.qti.hardware.wifi.hostapd@1.2::IHostapdVendor default | peripheral daemon, no VINTF HAL declaration |
| T2 | `hostapd_fst` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/hostapd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `hwdiag` | core | etc/init/yepdiag.rc | `/vendor/bin/hwdiag` | seclabel u:r:hwdiag:s0 | peripheral daemon, no VINTF HAL declaration |
| T2 | `ifaa_check` | main | etc/init/nvram.rc | `vendor/bin/ifaa_product` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `iop` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/iop` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `iprenew_bond0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_bt-pan` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_p2p` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_wigig0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `iprenew_wlan0` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/dhcpcd` | - | DHCP client instances, all oneshot+disabled |
| T2 | `irsc_util` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/irsc_util` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `loc_launcher` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/loc_launcher` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `mlid` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/mlid` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `mmi_diag` | main | etc/init/hw/init.qcom.factory.rc | `/system_ext/bin/mmi_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `nqnfcinfo` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/nqnfcinfo` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `nvram_cc` | main | etc/init/nvram.rc | `/system/vendor/bin/nvram_cc` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `poweroffhandler` | core | etc/init/hw/init.qcom.rc | `/system/vendor/bin/poweroffhandler` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `poweropt-service` | main | etc/init/poweropt-service.rc | `/vendor/bin/poweropt-service` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `profiler_daemon` | late_start | etc/init/hw/init.qcom.rc | `/system/bin/profiler_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ptt_ffbm` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ptt_socket_app` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ptt_socket_app` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ptt_socket_app` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-c_core-sh` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.class_core.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-c_main-sh` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/init.class_main.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-post-boot` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.post_boot.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcom-sh` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qcomsysd` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/qcom-system-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qdcmss` | late_start | etc/init/qdcmss.rc | `/vendor/bin/qdcmss` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qfp-daemon` | late_start | etc/init/init_qfp_daemon.rc | `/vendor/bin/qfp-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qlogd` | main | etc/init/hw/init.qcom.rc | `/system/xbin/qlogd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qmiproxy` | main | etc/init/hw/init.qcom.rc | `/system/bin/qmiproxy` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qseeproxydaemon` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/qseeproxydaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qti-media` | main | etc/init/init.qti.media.rc | `/vendor/bin/init.qti.media.sh` | seclabel u:r:vendor_qti_media:s0 | peripheral daemon, no VINTF HAL declaration |
| T2 | `qti_display_boot` | main | etc/init/init.qti.display_boot.rc | `/vendor/bin/init.qti.display_boot.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qvop-daemon` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/qvop-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `qvrd_vndr` | late_start | etc/init/qvrd_vndr.rc | `/vendor/bin/hw/qvrservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `ssgqmigd` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/ssgqmigd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `sxrd` | late_start | etc/init/sxrd.rc | `/vendor/bin/hw/sxrservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `time_daemon` | main | etc/init/init.time_daemon.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/time_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor-sensor-sh` | late_start | etc/init/vendor.sensors.qti.rc | `/vendor/bin/init.qcom.sensors.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.LKCore-dbg` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/LKCore` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.LKCore-rel` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/LKCore` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.atfwd` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/ATFWD-daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.audio_tc101` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc102` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc103` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc104` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc11` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc222` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc225` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc228` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc229` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc230` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc246` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc247` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc250` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc251` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc252` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc253` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc51` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc53` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.audio_tc56` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mm-audio-ftm` | - | factory audio FTM tool, oneshot+disabled |
| T2 | `vendor.cnd` | main | etc/init/cnd.rc | `/system/vendor/bin/cnd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.cnss_diag` | main | etc/init/hw/init.target.rc | `/system/vendor/bin/cnss_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.dataadpl` | main | etc/init/dataadpl.rc | `/system/vendor/bin/adpl` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.dataqti` | main | etc/init/dataqti.rc | `/system/vendor/bin/qti` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.hbtp` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hbtp_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.hvdcp_opti` | main | etc/init/vendor.qti.hardware.charger_monitor@1.0-service.rc | `/vendor/bin/hvdcp_opti` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ims_rtp_daemon` | main | etc/init/ims_rtp_daemon.rc | `/vendor/bin/ims_rtp_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsdatadaemon` | main | etc/init/imsdatadaemon.rc | `/vendor/bin/imsdatadaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsqmidaemon` | main | etc/init/imsqmidaemon.rc | `/vendor/bin/imsqmidaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.imsrcsservice` | main | etc/init/imsrcsd.rc | `/vendor/bin/imsrcsd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ipacm-diag` | main | etc/init/ipacm-diag.rc | `/system/vendor/bin/ipacm-diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mdm_helper` | core | etc/init/hw/init.target.rc | `/vendor/bin/mdm_helper` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mdm_launcher` | core | etc/init/hw/init.target.rc | `/vendor/bin/sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mmid` | - | etc/init/hw/init.qcom.factory.rc | `/vendor/bin/mmid` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.move_wifi_data` | main | etc/init/hw/init.qcom.rc | `/system/bin/move_wifi_data.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbal_lb` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbalance` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.msm_irqbl_sdm630` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/msm_irqbalance` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.mutualex` | main | etc/init/mutualex.rc | `/vendor/bin/mutualex` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.netmgrd` | main | etc/init/netmgrd.rc | `/system/vendor/bin/netmgrd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.port-bridge` | main | etc/init/port-bridge.rc | `/system/vendor/bin/port-bridge` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.power_off_alarm` | core | etc/init/hw/init.qcom.rc | `/vendor/bin/power_off_alarm` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.qcc-trd` | late_start | etc/init/init.qdmastats.rc | `/system/vendor/bin/qcc-trd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.qmipriod` | main | etc/init/qmipriod.rc | `/system/vendor/bin/qmipriod` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ril-daemon2` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/rild` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ril-daemon3` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/rild` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.sensingdaemon` | hal | etc/init/hw/init.qcom.rc | `/vendor/bin/sensingdaemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.shsusrd` | main | etc/init/shsusrd.rc | `/system/vendor/bin/shsusrd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ss_ramdump` | main | etc/init/hw/init.qcom.rc | `/system/vendor/bin/subsystem_ramdump` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssgtzd` | late_start | etc/init/ssgtzd.rc | `/vendor/bin/ssgtzd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssr_diag` | late_start | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ssr_diag` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.ssr_setup` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/ssr_setup` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.tlocd` | late_start | etc/init/tloc_daemon.rc | `/vendor/bin/tloc_daemon` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.vppservice` | hal | etc/init/vppservice.rc | `/vendor/bin/vppservice` | interface vendor.qti.hardware.vpp@1.1::IHidlVppService vppService; interface vendor.qti.hardware.vpp@1.2::IHidlVppService vppService; interface vendor.qti.hardware.vpp@1.3::IHidlVppService vppService | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wifilearner` | main | etc/init/vendor.qti.hardware.wifi.wifilearner@1.0-service.rc | `/system/vendor/bin/wifilearner` | interface vendor.qti.hardware.wifi.wifilearner@1.0::IWifiStats wifiStats | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wigig_hostapd` | late_start | etc/init/vendor.qti.hardware.wigig.supptunnel@1.0-service.rc | `/vendor/bin/hw/hostapd` | interface android.hardware.wifi.hostapd@1.0::IHostapd wigighostapd; interface android.hardware.wifi.hostapd@1.1::IHostapd wigighostapd; interface android.hardware.wifi.hostapd@1.2::IHostapd wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.0::IHostapdVendor wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.1::IHostapdVendor wigighostapd; interface vendor.qti.hardware.wifi.hostapd@1.2::IHostapdVendor wigighostapd | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor.wigig_supplicant` | main | etc/init/hw/init.qcom.rc | `/vendor/bin/hw/wpa_supplicant` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vendor_flash_recovery` | main | etc/init/vendor_flash_recovery.rc | `/vendor/bin/install-recovery.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `vm_bms` | - | etc/init/hw/init.qcom.rc | `/vendor/bin/vm_bms` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wfdhdcphalservice` | main | etc/init/android.hardware.drm@1.1-service.wfdhdcp.rc | `/vendor/bin/wfdhdcphalservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wfdvndservice` | main | etc/init/wfdvndservice.rc | `/vendor/bin/wfdvndservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi-crda` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.crda.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi-sdio-on` | late_start | etc/init/hw/init.qcom.rc | `/vendor/bin/init.qcom.sdio.sh` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifi_ftmd` | - | etc/init/hw/init.qcom.rc | `/system/vendor/bin/wifi_ftmd` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wifidisplayhalservice` | main | etc/init/com.qualcomm.qti.wifidisplayhal@1.0-service.rc | `/vendor/bin/wifidisplayhalservice` | - | peripheral daemon, no VINTF HAL declaration |
| T2 | `wigighalsvc` | hal | etc/init/vendor.qti.hardware.wigig.supptunnel@1.0-service.rc | `/vendor/bin/wigighalsvc` | interface vendor.qti.hardware.wigig.supptunnel@1.0::ISuppTunnelProvider default | peripheral daemon, no VINTF HAL declaration |
| T2 | `wigignpt` | hal | etc/init/hw/init.qcom.rc | `/vendor/bin/wigignpt` | interface vendor.qti.hardware.wigig.netperftuner@1.0::INetPerfTuner default | peripheral daemon, no VINTF HAL declaration |
| T2 | `wpa_supplicant` | main | etc/init/android.hardware.wifi.supplicant-service.rc,etc/init/hw/init.qcom.rc | `/vendor/bin/hw/wpa_supplicant` | interface android.hardware.wifi.supplicant@1.0::ISupplicant default; interface android.hardware.wifi.supplicant@1.1::ISupplicant default; interface android.hardware.wifi.supplicant@1.2::ISupplicant default; interface android.hardware.wifi.supplicant@1.3::ISupplicant default; interface vendor.qti.hardware.wifi.supplicant@2.0::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.1::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.2::ISupplicantVendor default; interface android.hardware.wifi.supplicant@1.0::ISupplicant default; interface android.hardware.wifi.supplicant@1.1::ISupplicant default; interface android.hardware.wifi.supplicant@1.2::ISupplicant default; interface android.hardware.wifi.supplicant@1.3::ISupplicant default; interface vendor.qti.hardware.wifi.supplicant@2.0::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.1::ISupplicantVendor default; interface vendor.qti.hardware.wifi.supplicant@2.2::ISupplicantVendor default | peripheral daemon, no VINTF HAL declaration |
| T3 | `alarm-hal-1-0` | hal | etc/init/vendor.qti.hardware.alarm@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.alarm@1.0-service` | interface vendor.qti.hardware.alarm@1.0::IAlarm default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `dms-hal-2-0` | hal | etc/init/vendor.dolby.hardware.dms@2.0-service.rc | `/vendor/bin/hw/vendor.dolby.hardware.dms@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `factory_hal_service` | hal | etc/init/vendor.lenovo.hardware.factory@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.factory@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `hqkitservice` | hal | etc/init/vendor.stc.hardware.hqkitservice@1.0-service.rc | `/vendor/bin/hw/vendor.stc.hardware.hqkitservice@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `ifaa-2-0` | hal | etc/init/vendor.qti.hardware.ifaa@2.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.ifaa@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `iop-hal-2-0` | hal | etc/init/vendor.qti.hardware.iop@2.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.iop@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `neuralnetworks_hal_service` | hal | etc/init/android.hardware.neuralnetworks@1.3-service-qti.rc | `/vendor/bin/hw/android.hardware.neuralnetworks@1.3-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `pasr-hal-1-0` | hal | etc/init/vendor.qti.power.pasrmanager@1.0-service.rc | `/vendor/bin/hw/vendor.qti.power.pasrmanager@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `perf-hal-2-2` | hal | etc/init/vendor.qti.hardware.perf@2.2-service.rc | `/vendor/bin/hw/vendor.qti.hardware.perf@2.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qccvndhalservice` | hal | etc/init/vendor.qti.hardware.qccvndhal@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.qccvndhal@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qteeconnector-hal-1-0` | hal | etc/init/vendor.qti.hardware.qteeconnector@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.qteeconnector@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `qti_esepowermanager_service_1_1` | hal | etc/init/vendor.qti.esepowermanager@1.1-service.rc | `/vendor/bin/hw/vendor.qti.esepowermanager@1.1-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `soter-1-0` | hal | etc/init/vendor.qti.hardware.soter@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.soter@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `tui_comm-1-0` | hal | etc/init/vendor.qti.hardware.tui_comm@1.0-service-qti.rc | `/vendor/bin/hw/vendor.qti.hardware.tui_comm@1.0-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor-factory-hal-1-0` | hal | etc/init/vendor.qti.hardware.factory@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.factory@1.0-service` | interface vendor.qti.hardware.factory@1.0::IFactory default; interface vendor.qti.hardware.factory@1.1::IFactory default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor-qti-media-c2-hal-1-0` | hal | etc/init/vendor.qti.media.c2@1.0-service.rc | `/vendor/bin/hw/vendor.qti.media.c2@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.bluetooth-1-0-qti` | hal | etc/init/android.hardware.bluetooth@1.0-service-qti.rc | `/vendor/bin/hw/android.hardware.bluetooth@1.0-service-qti` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.camera-provider-2-4` | hal | etc/init/android.hardware.camera.provider@2.4-service_64.rc | `/vendor/bin/hw/android.hardware.camera.provider@2.4-service_64` | interface android.hardware.camera.provider@2.4::ICameraProvider legacy/0; interface vendor.qti.hardware.camera.postproc@1.0::IPostProcService camerapostprocservice | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.capabilityconfigstore` | hal | etc/init/vendor.qti.hardware.capabilityconfigstore@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.capabilityconfigstore@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.cas-hal-1-2` | hal | etc/init/android.hardware.cas@1.2-service.rc | `/vendor/bin/hw/android.hardware.cas@1.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.drm-widevine-hal-1-3` | hal | etc/init/android.hardware.drm@1.3-service.widevine.rc | `/vendor/bin/hw/android.hardware.drm@1.3-service.widevine` | interface android.hardware.drm@1.0::ICryptoFactory widevine; interface android.hardware.drm@1.0::IDrmFactory widevine; interface android.hardware.drm@1.1::ICryptoFactory widevine; interface android.hardware.drm@1.1::IDrmFactory widevine; interface android.hardware.drm@1.2::ICryptoFactory widevine; interface android.hardware.drm@1.2::IDrmFactory widevine; interface android.hardware.drm@1.3::ICryptoFactory widevine; interface android.hardware.drm@1.3::IDrmFactory widevine; interface android.hidl.base@1.0::IBase widevine | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.fps_hal` | late_start | etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc | `/vendor/bin/hw/android.hardware.biometrics.fingerprint@2.1-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.battery-hal-2-0` | hal | etc/init/vendor.lenovo.hardware.battery@2.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.battery@2.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.misc-hal-1-0` | hal | etc/init/vendor.lenovo.hardware.misc@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.misc@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.lenovo.performance-hal-1-0` | hal | etc/init/vendor.lenovo.hardware.performance@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.performance@1.0-service` | interface vendor.lenovo.hardware.performance@1.0::IPerformance default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.limits-hal` | hal | etc/init/vendor.qti.hardware.limits@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.limits@1.0-service` | interface vendor.qti.hardware.limits@1.0::ILimits default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.media.omx` | main | etc/init/android.hardware.media.omx@1.0-service.rc | `/vendor/bin/hw/android.hardware.media.omx@1.0-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.move_data_sh` | late_start | etc/init/android.hardware.drm@1.3-service.widevine.rc | `/system/bin/move_widevine_data.sh` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.servicetracker-1-2` | hal | etc/init/vendor.qti.hardware.servicetracker@1.2-service.rc | `/vendor/bin/hw/vendor.qti.hardware.servicetracker@1.2-service` | - | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T3 | `vendor.wifi_hal_legacy` | hal | etc/init/android.hardware.wifi@1.0-service.rc | `/vendor/bin/hw/android.hardware.wifi@1.0-service` | interface android.hardware.wifi@1.0::IWifi default; interface android.hardware.wifi@1.1::IWifi default; interface android.hardware.wifi@1.2::IWifi default; interface android.hardware.wifi@1.3::IWifi default; interface android.hardware.wifi@1.4::IWifi default | peripheral HAL declared in the vendor VINTF manifest; isolate only together with its manifest fragment |
| T4 | `boringssl_self_test32_vendor` | - | etc/init/boringssl_self_test.rc | `/vendor/bin/boringssl_self_test32` | reboot_on_failure reboot,boringssl-self-check-failed | reboot_on_failure: a failed self-test triggers a reboot, so this is a candidate reset source (test-024 stopped near it) |
| T4 | `boringssl_self_test64_vendor` | - | etc/init/boringssl_self_test.rc | `/vendor/bin/boringssl_self_test64` | reboot_on_failure reboot,boringssl-self-check-failed | reboot_on_failure: same reset hazard as the 32-bit variant |
| T4 | `display-color-hal-1-0` | hal | etc/init/vendor.display.color@1.0-service.rc | `/vendor/bin/hw/vendor.display.color@1.0-service` | - | QDCM colour service; observed exiting and restarting repeatedly in test-076 r2 |
| T4 | `display_hal_service` | hal | etc/init/vendor.lenovo.hardware.display@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.display@1.0-service` | interface vendor.lenovo.hardware.display@1.0::IDisplay default | Lenovo display extension; may own panel brightness / DC dimming, overlap with KTZ8866 work is unresolved |
| T4 | `qspmhal` | hal | etc/init/vendor.qti.qspmhal@1.0-service.rc | `/vendor/bin/vendor.qti.qspmhal@1.0-service` | - | IQspmhal; listed as a known crash source in the hand-off, no matching log in this worktree |
| T4 | `sensorscal-hal-1-0` | hal | etc/init/vendor.qti.hardware.sensorscalibrate@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.sensorscalibrate@1.0-service` | - | ISensorsCalibrate; sensors factory calibration only |
| T4 | `tinnokeyboard` | hal | etc/init/vendor.qti.hardware.tinno_keyboard@1.0-service.rc | `/vendor/bin/hw/vendor.qti.hardware.tinno_keyboard@1.0-service` | interface vendor.qti.hardware.tinno_keyboard@1.0::ITinnoKeyBoard default; interface vendor.qti.hardware.tinno_keyboard@1.0::ITinnoKeyBoard default | magnetic-keyboard HAL; input is not on the display path |
| T4 | `touchscreen_hal_service` | hal | etc/init/vendor.lenovo.hardware.touchscreen@1.0-service.rc | `/vendor/bin/hw/vendor.lenovo.hardware.touchscreen@1.0-service` | interface vendor.lenovo.hardware.touchscreen@1.0::ITouchscreen default | Lenovo touch extension; kernel evdev already feeds InputReader, so this is an extra, not a requirement |
| T4 | `vendor.dspservice` | hal | etc/init/vendor.qti.hardware.dsp@1.0-service.rc | `/vendor/bin/dspservice` | interface vendor.qti.hardware.dsp@1.0::IDspService dspservice | IDspService; listed as a known crash source in the hand-off, no matching log in this worktree |
| T4 | `vendor.mot.input-hal-1-1` | hal | etc/init/motorola.hardware.input@1.1-service.rc | `/vendor/bin/hw/motorola.hardware.input@1.1-service` | - | Motorola input HAL; same reasoning as tinno_keyboard |
| T4 | `vendor.qti.vibrator` | hal | etc/init/vendor.qti.hardware.vibrator.service.rc | `/vendor/bin/hw/vendor.qti.hardware.vibrator.service` | - | IVibrator; haptics only, but declared in VINTF |
| T4 | `vendor.sensors-hal-2-0-multihal` | hal | etc/init/android.hardware.sensors@2.0-service-multihal.rc | `/vendor/bin/hw/android.hardware.sensors@2.0-service.multihal` | - | ISensors; SensorService tolerates absence but SystemUI rotation/light sensors retry |
| T4 | `vendor.sensors.qti` | core | etc/init/vendor.sensors.qti.rc | `/vendor/bin/sensors.qti` | - | core sensors daemon; pairs with the sensors HAL |
