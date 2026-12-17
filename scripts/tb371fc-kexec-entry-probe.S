/* SPDX-License-Identifier: GPL-2.0-only */
/* ARM64 Image header and a PSCI reset observable after a kexec handoff. */
.text
.global _start
_start:
    b probe
    nop
    .quad 0                      // text_offset
    .quad 0x1000                 // image_size
    .quad 0xa                    // 4 KiB, relocatable
    .quad 0, 0, 0
    .ascii "ARM\144"
    .long 0

probe:
    movz w0, #9
    movk w0, #0x8400, lsl #16     // PSCI SYSTEM_RESET, SMC32
    mov x1, xzr
    mov x2, xzr
    mov x3, xzr
    smc #0                       // TB371FC runtime /psci method = "smc"
1:  wfe                          // Preserve a stable state if firmware returns.
    b 1b
