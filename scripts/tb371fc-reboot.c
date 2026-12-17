/* SPDX-License-Identifier: GPL-2.0-only */
typedef unsigned long word;

static word syscall4(word number, word a, word b, word c, word d)
{
	register word x0 __asm__("x0") = a;
	register word x1 __asm__("x1") = b;
	register word x2 __asm__("x2") = c;
	register word x3 __asm__("x3") = d;
	register word x8 __asm__("x8") = number;

	__asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x8) : "memory");
	return x0;
}

void _start(void)
{
	static const char target[] = "bootloader";

	/* If RESTART2 returns, fall back to an ordinary ARM64 restart. */
	syscall4(142, 0xfee1dead, 0x28121969, 0xa1b2c3d4, (word)target);
	syscall4(142, 0xfee1dead, 0x28121969, 0x01234567, 0);
	syscall4(93, 1, 0, 0, 0);
	__builtin_unreachable();
}
