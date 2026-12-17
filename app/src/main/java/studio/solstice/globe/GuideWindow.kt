package studio.solstice.globe

import android.os.SystemClock
import android.util.Log
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import kotlin.math.cos
import kotlin.math.sin

internal const val GUIDE_ID = "SolsticeGuide"

internal class Signature {
    private var last = -10000L
    private var count = 0
    fun press(ms:Long):Boolean {
        if(ms-last>4500 || ms<last) count=0
        if(ms-last in 0..69) return false
        last=ms
        count++
        if(count<5) return false
        count=0
        return true
    }
}

private val snow = Color(0xfff6fbff)
private val quiet = Color(0xffc6d7df)
private val seasonInks = listOf(Color(0xff9ee6fa),Color(0xffffacbf),Color(0xffffda78),Color(0xffff9769))

@Composable
private fun SeasonMark(i:Int) {
    val ink=seasonInks[i]
    Canvas(Modifier.size(44.dp)) {
        val c=center
        val r=size.width*.45f
        fun at(a:Double,f:Float)=c+Offset(cos(a).toFloat()*f*r,sin(a).toFloat()*f*r)
        when(i) {
            0 -> for (k in 0..5) {
                val a=k*Math.PI/3
                drawLine(ink,c,at(a,1f),3.dp.toPx(),StrokeCap.Round)
                for (s in listOf(-1,1)) drawLine(ink,at(a,.47f),at(a+.31*s,.79f),2.5.dp.toPx(),StrokeCap.Round)
            }
            1 -> {
                for(k in 0..4)drawCircle(ink,r*.38f,at(k*Math.PI*.4-1.57,.57f))
                drawCircle(Color(0xff613244),r*.16f,c)
            }
            2 -> {
                drawCircle(ink,r*.5f,c)
                for(k in 0..7)drawLine(ink,at(k*Math.PI/4,.72f),at(k*Math.PI/4,1f),3.dp.toPx(),StrokeCap.Round)
            }
            else -> {
                val leaf=androidx.compose.ui.graphics.Path()
                leaf.moveTo(c.x,c.y-r)
                for((x,y) in listOf(.22f to -.39f,.46f to -.52f,.4f to -.08f,.91f to -.25f,.76f to .07f,1f to .15f,
                    .42f to .52f,.55f to .67f,0f to .57f,-.55f to .67f,-.42f to .52f,-1f to .15f,-.76f to .07f,-.91f to -.25f,
                    -.4f to -.08f,-.46f to -.52f,-.22f to -.39f)) leaf.lineTo(c.x+x*r,c.y+y*r)
                leaf.close()
                drawPath(leaf,ink)
                drawLine(ink,c,at(Math.PI/2,1f),3.dp.toPx())
            }
        }
    }
}

@Composable
internal fun GuideWindow(onSignature:()->Unit) {
    val windows=LocalSpatialNavigator.current
    val sequence=remember { Signature() }
    DisposableEffect(Unit) {
        Log.i("Solstice","Guide opened")
        onDispose { Log.i("Solstice","Guide closed") }
    }
    val background=Brush.linearGradient(listOf(Color(0xef142d40),Color(0xf0121f2e),Color(0xf0232330)))
    Column(Modifier.fillMaxSize().clip(RoundedCornerShape(40.dp)).background(background)
        .padding(horizontal=46.dp,vertical=32.dp)) {
        Row(verticalAlignment=Alignment.CenterVertically,modifier=Modifier.fillMaxWidth()) {
            Text("桌上四季水晶球",fontSize=38.sp,fontWeight=FontWeight.Bold,color=snow)
            Spacer(Modifier.weight(1f))
            Box(Modifier.size(56.dp).clip(CircleShape).background(Color(0x20ffffff))
                .clickable { windows.closeWindowContainer() },contentAlignment=Alignment.Center) {
                Canvas(Modifier.size(19.dp)) {
                    drawLine(snow,Offset.Zero,Offset(size.width,size.height),3.dp.toPx(),StrokeCap.Round)
                    drawLine(snow,Offset(size.width,0f),Offset(0f,size.height),3.dp.toPx(),StrokeCap.Round)
                }
            }
        }
        Spacer(Modifier.height(14.dp))
        Text("轻点底座上的图案换季，再点一次可开关天气。",fontSize=23.sp,color=quiet)
        Spacer(Modifier.height(25.dp))
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(26.dp)).background(Color(0x11ffffff))
            .padding(vertical=17.dp)) {
            for(i in listOf(1,2,3,0)) {
                Column(Modifier.weight(1f),horizontalAlignment=Alignment.CenterHorizontally) {
                    SeasonMark(i)
                    Spacer(Modifier.height(5.dp))
                    Text(listOf("冬 · 雪橇","春 · 蝴蝶","夏 · 鲸鱼","秋 · 猫头鹰")[i],
                        fontSize=21.sp,fontWeight=FontWeight.Medium,color=seasonInks[i])
                }
            }
        }
        Spacer(Modifier.height(25.dp))
        @Composable fun line(key:String,detail:String) {
            Row(modifier=Modifier.fillMaxWidth().padding(vertical=10.dp),verticalAlignment=Alignment.CenterVertically) {
                Text(key,modifier=Modifier.width(123.dp),fontSize=23.sp,fontWeight=FontWeight.SemiBold,color=snow)
                Text(detail,fontSize=22.sp,color=quiet)
            }
        }
        line("转动","单手按住球身左右拖动，寻找下一个季节。")
        line("缩放","双手捏住球身，开合缩放，也可以同时旋转。")
        line("小访客","轻点玻璃召唤访客，出现后再点一次试试。")
        line("拨云","用手指或射线划过上方的云，看它随风散开。")
        line("摆放","拖动系统窗口把手，让底座与桌面齐平。")
        Spacer(Modifier.weight(1f))
        Box(Modifier.fillMaxWidth().height(1.dp).background(Color(0x26ffffff)))
        Row(Modifier.fillMaxWidth().padding(top=12.dp),verticalAlignment=Alignment.CenterVertically) {
            Text("作者",fontSize=21.sp,color=quiet)
            Text("Daachun",fontSize=25.sp,color=Color(0xffffda93),fontWeight=FontWeight.SemiBold,
                modifier=Modifier.clip(RoundedCornerShape(18.dp)).clickable {
                    if(sequence.press(SystemClock.uptimeMillis())) {
                        windows.closeWindowContainer()
                        onSignature()
                    }
                }.padding(horizontal=16.dp,vertical=15.dp))
            Spacer(Modifier.weight(1f))
            Text("四季玩法",fontSize=20.sp,color=quiet)
        }
    }
}
