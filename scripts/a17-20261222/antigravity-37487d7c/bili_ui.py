import re, subprocess, sys, xml.etree.ElementTree as ET
ADB = r'E:\android-sdk\platform-tools\adb.exe'
SER = '<DEVICE_SERIAL>'

def sh(cmd):
    return subprocess.check_output([ADB, '-s', SER, 'shell', cmd], text=True, encoding='utf-8', errors='replace')

def dump_ui():
    sh('uiautomator dump /data/local/tmp/ui.xml >/dev/null 2>&1')
    raw = sh('cat /data/local/tmp/ui.xml')
    root = ET.fromstring(raw)
    items = []
    for n in root.iter('node'):
        t = (n.attrib.get('text') or '').strip()
        d = (n.attrib.get('content-desc') or '').strip()
        rid = (n.attrib.get('resource-id') or '').strip()
        cl = n.attrib.get('clickable') == 'true'
        b = n.attrib.get('bounds', '')
        if t or d or ('search' in rid.lower()) or ('edit' in n.attrib.get('class', '').lower()):
            if any(k in (t + d + rid).lower() for k in ['搜索', 'search', 'hdr', '画质', '清晰', '超清', '真彩', '4k', '8k', '播放', '杜比', '全屏', 'tv.danmaku.bili:id/expand', 'edit']) or cl or 'TextView' in n.attrib.get('class', ''):
                items.append((t, d, rid, cl, b))
    return items

def center(bounds):
    m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
    return (int(m[1]) + int(m[3])) // 2, (int(m[2]) + int(m[4])) // 2

def set_low_vol():
    for _ in range(14):
        out = sh('cmd media_session volume --stream 3 --get')
        m = re.search(r'volume is (\d+)', out)
        v = int(m[1]) if m else -1
        if 0 <= v <= 1:
            print('VOL_CONFIRMED=', v)
            return v
        sh('input keyevent 25')
    out = sh('cmd media_session volume --stream 3 --get')
    print('VOL_AFTER_KEYS=', out.strip())
    return -1

if __name__ == '__main__':
    if sys.argv[1:] == ['vol']:
        set_low_vol()
    elif sys.argv[1:] == ['dump']:
        for it in dump_ui()[:80]:
            print(it)
    elif sys.argv[1:] == ['search']:
        set_low_vol()
        items = dump_ui()
        for it in items:
            if '搜索' in (it[0] + it[1]) or 'search' in it[2].lower():
                print('CAND:', it)
