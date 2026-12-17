from pathlib import Path
import sys


source = Path(sys.argv[1]) / 'arch/arm64/kernel'
files = {'cpu-reset.h': '__noreturn cpu_soft_restart(',
         'machine_kexec.c': '\tcpu_soft_restart(reboot_code_buffer_phys,'}
for name, old in files.items():
    path = source / name
    original = path.read_text()
    assert original.count(old) == 1, name
    revised = original.replace(old, old.replace('cpu_soft_restart', 'kexec_cpu_soft_restart'), 1)
    if name == 'cpu-reset.h':
        revised = revised.replace('static inline void __noreturn kexec_cpu_soft_restart(unsigned long entry,\n'
                                  '\t\t\t\t\t       unsigned long arg0,\n'
                                  '\t\t\t\t\t       unsigned long arg1,\n'
                                  '\t\t\t\t\t       unsigned long arg2)',
                                  '/* Keep the vendor two-argument reset declaration separate. */\n'
                                  'static inline void __noreturn\n'
                                  'kexec_cpu_soft_restart(unsigned long entry, unsigned long arg0,\n'
                                  '\t\t       unsigned long arg1, unsigned long arg2)')
    else:
        revised = revised.replace('kexec_cpu_soft_restart(reboot_code_buffer_phys, kimage->head, kimage->start, 0);',
                                  'kexec_cpu_soft_restart(reboot_code_buffer_phys, kimage->head,\n'
                                  '\t\t\t       kimage->start, 0);')
    path.write_text(revised)
