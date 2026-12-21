from pathlib import Path
d=Path(__file__).resolve().parent
src=(d.parent/'SceneWindowRootView.kt').read_text()
def fragment(txt):
 start=txt.index("    private fun isValidEvent(ev: MotionEvent): Boolean")
 return txt[start:txt.index("\n    }",start)+6]
core=fragment(src)
s="""@file:Suppress("UNUSED_PARAMETER")
import androidx.collection.MutableIntSet
private object Log { fun w(t:String,s:String){} }
private const val TAG="SceneWindowRootView"
private class MotionEvent(val actionMasked:Int, val ids:List<Int>, val actionIndex:Int=0,
        val downTime:Long=100L, val deviceId:Int=7, val displayId:Int=0, val source:Int=4098) {
    val pointerCount get() = ids.size
    fun getPointerId(i:Int):Int = ids[i]
    companion object {
        const val ACTION_OUTSIDE=4
        const val ACTION_DOWN=0
        const val ACTION_MOVE=2
        const val ACTION_UP=1
        const val ACTION_CANCEL=3
        const val ACTION_POINTER_DOWN=5
        const val ACTION_POINTER_UP=6
    }
}
private class Subject {
    private val validPointerIds=MutableIntSet()
"""+core+"""
    fun feed(e:MotionEvent)=isValidEvent(e)
}
fun main(){
    var count=0
    fun seq(name:String, expected:String, vararg es:MotionEvent){
        val inst=Subject()
        val pattern=es.joinToString(""){if(inst.feed(it)) "Y" else "N"}
        check(pattern==expected){"$name expected=$expected got=$pattern"}
        println("MATCH $name accepted=$pattern")
        count++
    }
    fun point(action:Int, time:Long=100, dev:Int=7, display:Int=0)=MotionEvent(action,listOf(0),0,time,dev,display)
    val down=point(0);val move=point(2);val up=point(1);val cancel=point(3)
    val add=MotionEvent(5,listOf(0,1),1)
    val remove=MotionEvent(6,listOf(0,1),1)
    seq("single","YYY",down,move,up)
    seq("normal-second-gesture","YYYYY",down,up,point(0,200),point(2,200),point(1,200))
    seq("two-finger","YYYYYY",down,add,MotionEvent(2,listOf(0,1)),remove,move,up)
    seq("same-DOWN-replay","YNYY",down,down,move,up)
    seq("prior-end-lost-different-downTime","YNYYY",down,point(0,200),point(2,200),point(1,200),point(0,300))
    seq("other-display-same-id","YNY",down,point(0,200,7,2),point(1,200,7,2))
    seq("other-device-same-id","YNY",down,point(0,200,9),point(1,200,9))
    seq("cancel-reentry","YYYY",down,cancel,point(0,200),point(1,200))
    seq("orphan-up-move","NN",up,move)
    seq("unrelated-up-after-duplicate","YNYN",down,point(0,200),up,point(2,200))
    seq("outside-does-not-consume-active","YYYY",down,point(4),move,up)
    seq("unknown-cancel","YNN",down,MotionEvent(3,listOf(1)),point(0,200))
    println("PASS matched current behavior in $count unit sequences. No Android window or device simulation.")
}
"""
(d/'Pointer.kt').write_text(s)
