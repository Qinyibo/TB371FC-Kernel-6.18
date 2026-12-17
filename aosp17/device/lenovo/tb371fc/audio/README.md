# TB371FC QPR2 audio

The QS playback path carries 48 kHz S16 stereo on MultiMedia1.
The board HAL maps it to four TDM slots L/R/L/R. AMIC1 uses the WCD938x
TX3 capture mixer and mono MultiMedia2. The HAL owns the speaker and
builtin-mic paths, including the last user's standby transition.

The sysbta split in 214f6cd and USB routing in ffbb6da put wireless and
USB ports outside primary. This QPR2 APEX exposes IModule/bluetooth and
IBluetoothAudioProviderFactory/default. Its Module::typeFromString
recognizes bluetooth, usb and r_submix. A legacy module named sysbta
would have no AIDL implementation here. USB needs the additional
IModule/usb fragment. Check both hotplug directions after installation.

For the vendor module layout, keep the two board drivers in vendor/lib/modules
and the QS calibration in the firmware search path. First-stage modules
supply the DSP, SoundWire, WCD and USB dependencies. Keep the two insmod
targets out of first-stage modules.load. Replace the old boot-completed RC
at the same path. Do not register a second core HAL. Verify card 0, PCM
0 playback, PCM 2 capture and the active physical thread after cold boot.
