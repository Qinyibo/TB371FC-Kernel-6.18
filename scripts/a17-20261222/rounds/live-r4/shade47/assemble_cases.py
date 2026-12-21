from pathlib import Path
import re,sys,hashlib
h=Path(__file__).resolve().parent
source=Path(sys.argv[1]) if len(sys.argv)>1 else h.parent/'SceneContainer.kt'
fixed=Path(sys.argv[2]) if len(sys.argv)>2 else h/'replay/packages/SystemUI/compose/features/src/com/android/systemui/scene/ui/composable/SceneContainer.kt'
tpl=(h/'LayoutHarness.txt').read_text()
def middle(s,a,b):
 i=s.index(a);return s[i:s.index(b,i)]
def extract(src,orig):
 t=src.read_text()
 code=middle(tpl,'@Composable\nprivate fun SUBJECT','private suspend fun CoroutineScope.runTrial')
 if orig:
    r=middle(t,'    val userActionsByContentKey:', '    if (DepthControllerCleanupFlag')
    c=middle(t,'    LaunchedEffect(\n        actionableContentKey,','    // Overlays use')
 else:
    r=middle(t,'    val actionBinding =','    if (DepthControllerCleanupFlag')
    c=middle(t,'    LaunchedEffect(actionBinding)','    // Overlays use')
 a=middle(t,'                    LaunchedEffect(scene) { scene.activate() }','                    // Render the scene.')
 for mark,value in [('READY',r),('COLLECT',c),('ACTIVATE',a)]:
    code=re.sub(r'(?m)^ +// BEGIN_'+mark+r'\n +// END_'+mark,lambda _:value,code)
    assert '// BEGIN_'+mark not in code and value.strip() in code
 for which,key in [('SCENE','sceneKey'),('OVERLAY','overlayKey')]:
    frag=middle(t,'                    key = '+key+',\n                    userActions =','                    effectFactory =')
    expr=frag.split('userActions =',1)[1].strip().rstrip(',')
    code=code.replace('READ_'+which,expr)
 return code.replace('SUBJECT','Original' if orig else 'Fixed')
out=tpl[:tpl.index('@Composable\nprivate fun SUBJECT')]+extract(source,True)+extract(fixed,False)+tpl[tpl.index('private suspend fun CoroutineScope.runTrial'):]
(h/'Extracted.kt').write_text(out)
print('Extracted blocks from',hashlib.sha256(source.read_bytes()).hexdigest(),hashlib.sha256(fixed.read_bytes()).hexdigest())
