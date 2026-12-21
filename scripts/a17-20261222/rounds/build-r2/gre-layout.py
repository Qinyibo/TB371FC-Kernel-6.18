"""Keep GRE state in conntrack's per-net allocation. No ABI override or symbol editing."""
from pathlib import Path
import difflib
root=Path('src')
dest=Path(__file__).resolve().parent
paths=['include/net/netns/conntrack.h','include/net/netfilter/nf_conntrack.h','include/net/netfilter/nf_conntrack_l4proto.h','net/netfilter/nf_conntrack_proto_gre.c']
texts=[(root/n).read_text() for n in paths]
a,b,c,d=texts
types=a[a.index('#ifdef CONFIG_NF_CT_PROTO_GRE\nenum gre_conntrack'):a.index('struct nf_ip_net {')]
member='#ifdef CONFIG_NF_CT_PROTO_GRE\n\tstruct nf_gre_net\tgre;\n#endif\n'
assert a.count(member)==1
a=a.replace(member,'').replace(types,'')
b=b.replace('struct nf_conntrack_net {',types+'struct nf_conntrack_net {',1)
spot='\tstruct nf_conntrack_net_ecache ecache;\n#endif\n'
assert b.count(spot)==1
b=b.replace(spot,spot+member)
assert c.count('return &net->ct.nf_ct_proto.gre;')==1
c=c.replace('return &net->ct.nf_ct_proto.gre;', 'return &nf_ct_pernet(net)->gre;')
start=d.index('static inline struct nf_gre_net *gre_pernet(')
end=d.index('\n}\n',start)+4
d=(d[:start]+d[end:]).replace('gre_pernet(net)','nf_gre_pernet(net)')
assert 'net->ct.nf_ct_proto.gre' not in d and 'nf_nf_' not in d
patch=''
for name,old,new in zip(paths,texts,[a,b,c,d]):
 assert old!=new
 patch+=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+name,'b/'+name))
(dest/'net35-gre.patch').write_bytes(patch.encode())
