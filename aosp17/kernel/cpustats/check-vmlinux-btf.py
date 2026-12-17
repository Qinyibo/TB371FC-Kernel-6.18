#!/usr/bin/env python3
"""Verify the three A17 CPU stats tracepoint typedefs in an actual kernel ELF."""
import ctypes as c
import os
import sys

lib=c.CDLL('libbpf.so.1')
ptr=c.c_void_p
def func(name, out, *args):
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=out
    return f
parse=func('btf__parse',ptr,c.c_char_p,ptr)
error=func('libbpf_get_error',c.c_long,ptr)
find=func('btf__find_by_name_kind',c.c_int,ptr,c.c_char_p,c.c_uint32)
get=func('btf__type_by_id',c.POINTER(c.c_uint32),ptr,c.c_uint32)
btf=parse(os.fsencode(sys.argv[1]),None)
if not btf or error(btf):
    sys.exit('invalid vmlinux BTF')
for name in ('sched_switch','cpu_frequency','sched_process_free'):
    i=find(btf, ('btf_trace_'+name).encode(),8)
    for kind in (8,2,13):  # typedef -> pointer -> function prototype
        if i<=0:
            sys.exit(f'{name}: missing type id {i}')
        t=get(btf,i)
        if not t or (t[1]>>24)&31 != kind:
            sys.exit(f'{name}: expected kind {kind} at type {i}')
        i=t[2]
    print(name,'FUNC_PROTO','parameters',t[1]&65535)
func('btf__free',None,ptr)(btf)
