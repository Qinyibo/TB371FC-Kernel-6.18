# TB371FC QSEECOM early module, 2026-12-12 CST

The previous boot loaded the ramdisk module with Build ID
`3ed9b1ae19bd69fd747f0496d248709ce62f5c67`. Its allocator lacked the
heap mask check. The vendor module was already newer, but its presence
did not identify the module loaded by the kernel.

The guard-only boot candidate replaces that one ramdisk file. The
kernel and device tree are byte-identical to the previous boot image.
The local same-ABI module has SHA-256
`ed7f3b4a72819f73c9480b27c1d6cee67b7f20a70203a2e46614ef7a96b9a4f1`.
Source and ELF checks identify the heap 27/19 mask and the rejection
path returning `-ENODEV`. This matches collaborator source commit
`063c1cb712d1ff0e83831ea1adc06f10053136ad` and the intent of the Batch 3
binary update `b8ad652cc34fa69c8871e4264a6b0cfdd0085760`.

The same test device booted to Android. The only written partition was
`boot_a`. Readback matched 66,764,800 bytes with SHA-256
`d2d387ce1e1eafa524698d1231326d68ede7797ae8eb5f198252b2f7f615d820`.
The running module's Build ID was
`17e22b7901d806e2aa514cf4d7442bfe21c94841`. This test verifies that
the guarded ELF is the live module. It does not exercise protected
allocation or certify fingerprint and Venus completion.

The existing overlay stays loaded by this single-change test image.
The no-overlay ramdisk stage also contains the guarded module.
