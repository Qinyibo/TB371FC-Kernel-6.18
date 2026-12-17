# A17 external storage and screenshots

On the RC19h vendor with the M1 boot, system_server stopped in
StorageManagerService.configureTranscoding / isHevcDecoderSupported while
getting the remote MediaCodecList. The generator was waiting for the
declared v4l2 store. Its init service used a copied data file with the wrong
execution label. WebView also waited in BpMediaPlayerService::getCodecList.
CE user 0 was unlocked, system unlocked users was empty and the emulated
volume was unmounted. Raw screencap worked but MediaStore lacked external_primary.

Apply remove-stalled-c2.sh only to a new RC19h vendor staging tree.
Use the matching M1 boot without the duplicate declaration. A17 provides
IComponentStore/software. Restore hardware decoding only with a native
service, matching ABI, SELinux domain and a successful codec query.

Verified on <DEVICE-SERIAL> after the M1 vendor transition on 2026-12-12.
The same vendor image also included the first board audio APEX.
No manual volume mount, storage reset or edits to stored user files.

* sys.boot_completed=1, CE and system unlocked users [0], emulated;0 mounted
* screencap -p produced 248414 bytes
* Settings + input keyevent 120 produced MediaStore external_primary image 66
* Pictures/Screenshots/Screenshot_20261211-182829.png, 1840x2944, 224530 bytes,
  is_pending=0, SHA-256 b88f0283f16af9598b13f379616be1beadb2bd44a512a1f85661e8a2a05cc994
* Gallery3D opened its content URI and rendered the captured Settings page.
  Device clock was in SST.
