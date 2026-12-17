"""TB371FC device-to-framework checks on regular manifest XML files (not checkvintf)."""
import re
from xml.etree import ElementTree as ET
from build import cat, check, erofs, sha

DEVICE = 'etc/vintf/compatibility_matrix.xml'
FRAMEWORK = 'system/etc/vintf/compatibility_matrix.device.xml'
SCHED = 'android.frameworks.schedulerservice'

def changes(images):
    device = cat(images['vendor'],DEVICE)
    fw = cat(images['system'],FRAMEWORK)
    check(sha(device).hexdigest()=='8e78eb01659440615821fa852bb8c228bb6287cd2709bd033b51015c3638d7b5','device matrix')
    check(sha(fw).hexdigest()=='27e5d3cc45aa09501a6bf974589afd66ce016a9f481669232bacd626876beb58','framework matrix')
    # No linked users found on this exact TB371FC vendor. Do not claim a provider.
    key = b'<hal format="hidl" optional="false">\n        <name>android.frameworks.schedulerservice</name>'
    check(device.count(key)==1,'scheduler dependency')
    new_device = device.replace(key,key.replace(b'false',b'true'))
    version = b'<sepolicy-version>31.0</sepolicy-version>'
    check(fw.count(version)==1,'version list')
    new_fw = fw.replace(version,b'<sepolicy-version>30.0</sepolicy-version>\n        '+version)
    return new_device,new_fw

def audit(images):
    device = ET.fromstring(cat(images['vendor'],DEVICE))
    fw = ET.fromstring(cat(images['system'],FRAMEWORK))
    manifest = ET.fromstring(cat(images['vendor'],'etc/vintf/manifest.xml'))
    level = int(manifest.get('target-level'))
    policy = manifest.findtext('sepolicy/version')
    check(policy==cat(images['vendor'],'etc/selinux/plat_sepolicy_vers.txt').decode().strip(),'policy version')
    versions = [v.text for v in fw.findall('sepolicy/sepolicy-version')]
    offers = {}
    ndk,sdk = set(),set()
    for part,base in [('system','system/etc/vintf/manifest'),('system_ext','etc/vintf/manifest')]:
        img = images[part]
        listing = erofs('dump','--ls','--path=/'+base,img).decode()
        fragments = re.findall(r'^\s*\d+\s+1\s+(\S+\.xml)$',listing,re.M)
        for path in [base+'.xml']+[base+'/'+n for n in fragments]:
            x = ET.fromstring(cat(img,path))
            ndk.update(v.text for v in x.findall('vendor-ndk/version'))
            sdk.update(v.text for v in x.findall('system-sdk/version'))
            for h in x.findall('hal'):
                if h.get('format')!='hidl' or not int(h.get('min-level','0'))<=level<=int(h.get('max-level','999999')):
                    continue
                for fq in h.findall('fqname'):
                    match = re.fullmatch(r'@(\d+)\.(\d+)::([^/]+)/(.+)',fq.text)
                    check(match is not None,fq.text)
                    major,minor,iface,instance = match.groups()
                    offers.setdefault((h.findtext('name'),major,iface,instance),[]).append((int(minor),path))
    rows = []
    for h in device.findall('hal'):
        name = h.findtext('name')
        optional = h.get('optional')=='true'
        if optional and name!=SCHED:
            continue
        check(h.get('format')=='hidl' and len(h.findall('version'))==1 and h.findall('interface'),name)
        major,minor = h.findtext('version').split('.')
        for iface in h.findall('interface'):
            check(iface.findall('instance') and not iface.findall('regex-instance'),name)
            for instance in iface.findall('instance'):
                key = (name,major,iface.findtext('name'),instance.text)
                matches = [path for v,path in offers.get(key,[]) if v>=int(minor)]
                rows.append(dict(name=name,version=h.findtext('version'),interface=key[2],instance=key[3],
                                 optional=optional,providers=matches))
    check(all(v.text in ndk for v in device.findall('vendor-ndk/version')),'vendor NDK')
    check(all(v.text in sdk for v in device.findall('system-sdk/version')),'system SDK')
    return dict(level=level,policy=policy,policy_supported=policy in versions,
                vendor_ndk=sorted(ndk),system_sdk=sorted(sdk),interfaces=rows,
                missing_required=[r['name'] for r in rows if not r['optional'] and not r['providers']])
