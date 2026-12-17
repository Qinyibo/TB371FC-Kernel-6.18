#!/usr/bin/env python3
"""Generate an OFFLINE ADSP+dummy-TDM DTB, never a boot or flash image."""
import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path
from audit_r2_audio_closure import boot_dtb, execute, pin, require, table

CANDIDATE = '45cdab603fbf3fbe3cb1633b70751abd7db552216516703a0c65e2bd08466b74'
R2_DTBO = 'c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
DSP = '/soc@0/remoteproc@17300000'
APR = DSP + '/glink-edge/apr'
AFE = APR + '/service@4/dais'
ASM = APR + '/service@7/dais'
ADM = APR + '/service@8/routing'
DIT = '/tb371fc-diag-codec'
CARD = '/tb371fc-tdm-diag'
TDM = AFE + '/dai@18'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('early_pas', type=Path)
    p.add_argument('r2_dtbo', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp)
        original, f, dtbo, applied = (w / n for n in ('base.dtb','modified.dtb','entry2.dtbo','applied.dtb'))
        original.write_bytes(boot_dtb(a.early_pas, CANDIDATE))
        shutil.copyfile(original, f)
        selected = list(table(pin(a.r2_dtbo, R2_DTBO)))[2]
        require(selected[0]['index'] == 2, 'expected active R2 DTBO index 2')
        dtbo.write_bytes(selected[1])
        def get(d, node, prop, kind):
            return execute('fdtget', '-t', kind, str(d), node, prop)
        def getx(d, n, p):
            return [int(x,16) for x in get(d,n,p,'x').split()]
        def put(n, p, t, *v):
            execute('fdtput','-t',t,str(f),n,p,*(f'{x:x}' if t == 'x' else x for x in v))
        def new(n):
            execute('fdtput','-c',str(f),n)
        def phandle(n):
            props = execute('fdtget','-p',str(f),n).splitlines()
            if 'phandle' in props:
                return getx(f,n,'phandle')[0]
            raw = execute('dtc','-q','-I','dtb','-O','dts',str(f))
            vals = [int(x,16) for x in re.findall(r'(?:linux,)?phandle = <(0x[0-9a-f]+)>;',raw)]
            val = max(vals, default=0) + 1
            require(0 < val < 0xffffffff, 'unable to allocate phandle')
            put(n,'phandle','x',val)
            return val

        require(get(original,DSP,'status','s') == 'okay', 'PAS not enabled')
        require(getx(original,AFE,'#sound-dai-cells') == [1], 'AFE cells mismatch')
        require(getx(original,ASM,'#sound-dai-cells') == [1], 'ASM cells mismatch')
        require(execute('fdtget','-l',str(original),AFE) == '', 'do not replace existing AFE DAI children')
        new(DIT)
        put(DIT,'compatible','s','linux,spdif-dit')
        put(DIT,'#sound-dai-cells','x',0)
        put(DIT,'status','s','disabled')
        a_ph,s_ph,m_ph,d_ph = (phandle(n) for n in (AFE,ASM,ADM,DIT))

        new(TDM)
        put(TDM,'reg','x',24)
        for k,v in {'sync-mode':0,'sync-src':1,'data-out':0,'invert-sync':1,'data-delay':1,'data-align':0}.items():
            put(TDM,'qcom,tdm-'+k,'x',v)
        new(CARD)
        put(CARD,'compatible','s','lenovo,tb371fc-tdm-diag')
        put(CARD,'model','s','TB371FC-TDM-Diagnostic')
        put(CARD,'status','s','disabled')
        fe = CARD+'/mm1'
        be = CARD+'/primary-tdm-rx'
        for n,label in ((fe,'MultiMedia1'),(be,'Primary TDM RX')):
            new(n)
            put(n,'link-name','s',label)
            new(n+'/cpu')
        put(fe+'/cpu','sound-dai','x',s_ph,0)
        put(be+'/cpu','sound-dai','x',a_ph,24)
        new(be+'/platform')
        put(be+'/platform','sound-dai','x',m_ph)
        new(be+'/codec')
        put(be+'/codec','sound-dai','x',d_ph)

        execute('fdtoverlay','-i',str(f),'-o',str(applied),str(dtbo))
        require(get(applied,DSP,'status','s') == 'okay', 'entry 2 disables PAS')
        for n in (DIT,CARD):
            require(get(applied,n,'status','s') == 'disabled', f'entry 2 unexpectedly activates {n}')
        require(get(applied,DIT,'compatible','s') == 'linux,spdif-dit', 'codec incompatible')
        require(getx(applied,be+'/codec','sound-dai') == getx(applied,DIT,'phandle'), 'bad dummy link')
        require(getx(applied,be+'/cpu','sound-dai') == getx(applied,AFE,'phandle')+[24], 'bad AFE link')
        require(getx(applied,fe+'/cpu','sound-dai') == getx(applied,ASM,'phandle')+[0], 'bad ASM link')
        require(getx(applied,be+'/platform','sound-dai') == getx(applied,ADM,'phandle'), 'bad ADM link')
        with a.output.open('xb') as out:
            out.write(f.read_bytes())
        print(json.dumps(dict(active_dtbo_index=2, pas='okay',
                              diagnostic_card='disabled', diagnostic_codec='disabled', dai=24)))


if __name__ == '__main__':
    main()
