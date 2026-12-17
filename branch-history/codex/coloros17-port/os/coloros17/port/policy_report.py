"""Map strict compiler failures to the files supplying the conflicting grants."""
from collections import Counter
import json
import re
from build import ROOT, check
OUT = ROOT/'out/c17-m1'

log = (OUT/'policy/strict.log').read_text()
pairs = Counter()
grants = Counter()
for section in log.split('neverallow check failed at ')[1:]:
    source = section.split(':',1)[0]
    sites = set(re.findall(r'^    allow at (\S+\.cil:\d+)',section,re.M))
    check(sites,section[:100])
    grants.update(sites)
    pairs[(source,tuple(sorted({s.split(':')[0] for s in sites})))] += 1
report = dict(conflicts=[dict(assertion=a,grants=g,count=c) for (a,g),c in pairs.most_common()],
              grant_sites=grants.most_common())
(OUT/'policy/conflicts.json').write_text(json.dumps(report,indent=2)+'\n')
print(pairs)
