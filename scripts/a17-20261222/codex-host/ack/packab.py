from pathlib import Path
s=Path(__file__).with_name("packgc.py").read_text()
s=s.replace("'OWNER_BUILT',","").replace("chk(bid('owner') not in [bid('control'),bid('gc')],'independent resource build')","")
s=s.replace("GC_BUILT","AB30_BUILT").replace("'gc'","'ab30'").replace("'gc/","'ab30/").replace("boot-gc-", "boot-ab30-")
s=s.replace('ac229e2c2928fd84033b5f69e8a3e5923c6f6bcb0631e1a038ca0dd32290c97f','b288453863e3800dae323809c2971d9a3e55c78fdf7bfed949005287cc4769cf')
s=s.replace("a=expand('control')","assert (B/'ab30/catalog.txt').read_text().count('41423330')==2 and '41423330' not in (B/'control/catalog.txt').read_text()\na=expand('control')")
Path(__file__).with_name("packab30.py").write_text(s,newline='\n')
