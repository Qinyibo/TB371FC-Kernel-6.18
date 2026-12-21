from pathlib import Path
import shutil
w=Path(__file__).parent
p=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'kernel'
s=(p/'pack23.py').read_text()
s=s.replace("live-1797795102.json","live.json").replace("dither","gc").replace("DITHER_BUILT","GC_BUILT")
s=s.replace('e5e366441a2b3c1b56257c70fc3bae63643e42197b0b6583fff165b8edce0820','ac229e2c2928fd84033b5f69e8a3e5923c6f6bcb0631e1a038ca0dd32290c97f')
s=s.replace("['CONTROL_EXACT','GC_BUILT'","['CONTROL_EXACT','OWNER_BUILT','GC_BUILT'")
s=s.replace("same(bid('reverse'),bid('control'),'rollback build')","same(bid('reverse'),bid('control'),'rollback build')\nchk(bid('owner') not in [bid('control'),bid('gc')],'independent resource build')")
s=s.replace("tempfile.TemporaryDirectory()","tempfile.TemporaryDirectory(dir=Path(__file__).parent)")
(w/'packgc.py').write_text(s,encoding='utf8',newline='\n')
shutil.copyfile(p/'tree.py',w/'tree.py')
