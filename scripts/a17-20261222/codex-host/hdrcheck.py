from review_tu import *
from statistics import mean
logs=['hdr01-1797821638369071500.json','hdr02-1797821776010659800.json','window01-1797822089781321500.json','window02-1797822179233707100.json','sink02-1797823062639005200.json']
def collect_scales():
    report=dict(content=[],physical=[],virtual=[],branch=[],failed=[],repeat=[])
    for name in logs:
        log=read(R/name)
        assert log['after']['dual'] and log['before']['bootTag']==log['after']['bootTag']
        assert log['volume']==log['endLevel']==1 and log['after']['screenOn']==False
        assert log['meta']['driver']==sha(W/'tu02.so')
        for r in log['runs']:
            lines=r['lines'];code=r['code']
            if 'failure' in r:
                report['failed'].append(dict(name=name,code=code,info=next(s for s in lines if s.startswith('ERROR')),readback=[s for s in lines if s.startswith('COMPOSED')][-1]))
                continue
            if code=='80':
                s=[a for a in lines if a.startswith('SINK_RESULT')]
                assert len(s)==4 and all('mismatch=0 down=0'in a for a in s)
                assert 'requested=43 image=43 actual=1 distinct=256'in s[2] and 'requested=43 image=43 actual=43 distinct=1024'in s[3]
                report['branch'].append(s)
                continue
            assert r['testLoaded'] and r['unloadBuiltin']
            assert 'KMS_COLOR_CAP result=-1 errno=95' in lines and 'KMS_END result=0'in lines
            if name.startswith('hdr02'):
                planes=[s for s in lines if s.startswith('PLANE id=')]
                assert len(planes)==8 and all('AB24=1 AB30=0 XB30=0 AR30=1 XR30=1'in s for s in planes)
                report['planes']=planes
                assert 'ALLOC fmt=43 dimensions=1840x2944 stride=1856 result=0' in lines
            if code=='93':continue
            assert 'HDR_EOS frames=12'in lines and 'HDR_END' in lines
            stream=next(s for s in lines if s.startswith('DECODE'))
            assert 'decoder=c2.v4l2.hevc.decoder hw=true'in stream
            item={'case':code,'clip':stream.split()[1][5:],'output':next(s for s in lines if s.startswith('FORMAT '))}
            ix=int(code[1])
            top=[940,509,502,723,940,855][ix]
            ref=[((top-64)*i//63)/876 for i in range(64)]
            scales=[]
            for line in [s for s in lines if s.startswith('SCALE')]:
                head,raw=line.split(' values=')
                numbers=list(map(float,raw.split(',')))
                assert len(numbers)==64 and 'opaque=64' in head and 'descents=0' in head and all(u<=v for u,v in zip(numbers,numbers[1:]))
                a=dict(re.findall(r'(\w+)=([^ ]+)',head))
                a.update(maximum=numbers[-1],minimum=numbers[0],codes=len(set(numbers)))
                if len(scales)<2:
                    assert a['codes']==64
                    a['maxAbsDiff']=max(abs(u-v) for u,v in zip(numbers,ref))
                    a['meanAbsDiff']=mean(abs(u-v) for u,v in zip(numbers,ref))
                scales.append(a)
            assert len(scales)==5 and scales[0]['out']=='RGBA_F16' and scales[1]['out']=='RGBA_1010102'
            item['samples']=scales
            if code[0]=='5':
                assert 'RAW correct=64/64 stride=7680'in lines
                report['repeat' if name.startswith('hdr02')else'content'].append(item)
            elif code[0]=='4':
                assert 'hdrOutputType=SDR' in r['sf'] and all('AB24' in a for a in r['scanout']if 'format=' in a)
                item['KMS']=[s.strip()for s in r['scanout']if any(k in s for k in ['format=','mode: "2944','dspp['])]
                item['SF']=r['sf'];report['physical'].append(item)
            elif name.startswith('window02'):
                recv=next(s for s in lines if s.startswith('RECEIVED '))
                assert 'hardware=1 ' in recv
                o=[s for s in lines if s.startswith('COMPOSED ')][-1]
                assert 'down=0'in o
                vals=list(map(int,o.split('values=')[1].split(',')))
                assert max(vals)>min(vals) and len(vals)==64 and vals==sorted(vals)
                item['received']=recv;item['composed']=vals;item['levels']=len(set(vals))
                report['virtual'].append(item)
    assert len(report['virtual'])==8 and len(report['physical'])==5
    assert all(a['composed']==b['composed'] for a,b in zip(report['virtual'][:4],report['virtual'][4:]))
    assert len(report['branch'])==2 and len(report['failed'])==1
    assert all(a['samples']==b['samples'] for a,b in zip(report['content'][2:5],report['repeat']))
    print('clip levels, peak, max RGB10 error in code steps')
    for i in report['content']:
        a=i['samples']
        print(i['clip'],[r['codes']for r in a],round(a[1]['maximum'],5),round(a[1]['maxAbsDiff']*1023,3))
    print('physical',[(i['case'],i['KMS'][:1])for i in report['physical']])
    print('post-composition',[(a['case'],a['levels'],a['composed'][-1])for a in report['virtual']])
    save(R/'hdr-flow.json',report)
    return report
if __name__=='__main__':collect_scales()
