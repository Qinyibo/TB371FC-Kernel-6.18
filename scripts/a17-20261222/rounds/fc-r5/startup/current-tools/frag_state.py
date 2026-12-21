"""Parse only structural active-fragment and page state on the named activity. Never retain raw details."""
from luna import *
filtering=r"""dumpsys activity """+CMP+r""" | grep -E '^( +)(Active Fragments:|Added Fragments:|FragmentManager misc state:|mAdded=|mHidden=|mUserVisibleHint=|mState=|mView=|mContainer=|mFragmentId=|mMenuVisible=|mResumed=)|^[ ]+(#[0-9]+: )?[A-Za-z0-9.$_]+Fragment\{|MainPlayPageFragment\{' | sed -E 's/(Fragment)\{.*/\1/;s/(mView=)[^ ]*\{([^ ]+ [VIG]).*/\1\2/;s/(mContainer=).*/\1shown/;s/ mWho=.*//;s/ mTag=.*//' | cut -c1-200"""
def hierarchy(t):
    data=sh(t,filtering)
    items=[]
    def category(name):
        if 'MainPlayPageFragment' in name:return 'home'
        if 'Explore' in name or 'Discover' in name:return 'explore'
        return 'other'
    for l in data.splitlines():
        m=re.match(r'^( +)(?:#\d+: )?([\w.$]+Fragment)$',l)
        if m:
            items.append(dict(indent=len(m[1]),fieldIndent=len(m[1])+(2 if l.strip().startswith('#') else 4),kind=category(m[2])))
        elif items and len(l)-len(l.lstrip())==items[-1]['fieldIndent']:
            item=items[-1]
            for k,v in re.findall(r'\b(mState|mAdded|mDetached|mHidden|mRemoving|mUserVisibleHint|mMenuVisible)=(true|false|[0-9]+)\b',l):
                item[k]=v if v.isdigit() else v=='true'
            v=re.search(r'\bmView=[a-f\d]+ ([VGI])',l)
            if v:item['root']=v[1]
    return data,items
def active(t):
    _,items=hierarchy(t)
    out={'home':0,'explore':0,'other':0,'addedHome':0,'hiddenHome':0}
    for r in items:
        if r.get('mAdded') is not True:continue
        if r['kind']=='home':
            out['addedHome']+=1
            if r.get('mHidden'):out['hiddenHome']+=1
        if (r.get('mHidden') is False and r.get('mRemoving') is False and r.get('mDetached') is False and
            r.get('mMenuVisible') is not False and r.get('root')=='V' and r.get('mState','').isdigit()):
            out[r['kind']]+=1
    return out
if __name__=='__main__':
    d=Pair()
    data,items=hierarchy(d.u)
    from collections import Counter
    print('rows',len(data.splitlines()),'kinds',Counter(p['kind'] for p in items),'active identifiers',Counter(k for p in items for k in p))
    print([q for q in items if q['kind'] in ('home','explore')][:5])
    print('head',[(len(k)-len(k.lstrip()),re.findall(r'^(Active Fragments:|Added Fragments:|FragmentManager misc state:|m\w+=|#\d+:)',k.strip())[:1])for k in data.splitlines()[:10]])
    d.verify()
