package studio.solstice.globe

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import kotlin.math.*
import kotlin.random.Random

/** All distances use globe radii. A visit has an arrival, interactive flight and exit. */
internal class Pageant(
    private val actors: Map<String, Entity>,
    private val clouds: List<Entity>,
    private val sparks: List<Entity>,
    private val joints: Map<String, TransformComponent>,
    private val stage: Entity,
    private val crossing: Entity,
    private val footlight: Entity
) : Choreography.Rig {
    companion object {
        val landscapes=setOf("dawn","lagoon","harvest")
        val visitors=listOf("sleigh","silk","whale","owl")
        val names=setOf("oculus","sleigh","parcel","silk","whale","owl",
            "dawn","lagoon","harvest","vortex","prism")
    }

    private val gates=listOf("","dawn","lagoon","harvest")
    private val transforms=mutableMapOf<Long,TransformComponent>()
    private var sample = -1L
    fun inspect(t:Long) { sample=t }
    private var season=-1
    private var next=0L
    private var started=-1L
    private var impulse=-9000L
    private var gust=-9000L
    private var wind=1f
    private var drop=-1L
    private var giftX=0f
    private var giftY=0f
    private var giftZ=0f
    private var lastX=0f
    private var lastY=0f
    private var lastZ=0f
    private var draft=0f
    private var lastWind=0L
    private var extraPhase=0f
    private var lastPose=0L
    private var inDoorway:Entity?=null
    private fun packThroughDoor(who:Entity?) {
        if (inDoorway==who) return
        inDoorway?.setParent(stage)
        inDoorway=who
        who?.setParent(crossing)
    }

    // Euler order Y Z X. All pivot translations were exported in the GLB.
    private fun orientation(yaw:Float,roll:Float,pitch:Float):Quat {
        val cy=cos(yaw*.5f); val sy=sin(yaw*.5f)
        val cz=cos(roll*.5f); val sz=sin(roll*.5f)
        val cx=cos(pitch*.5f); val sx=sin(pitch*.5f)
        return Quat(sy*sz*cx+cy*cz*sx,sy*cz*cx+cy*sz*sx,cy*sz*cx-sy*cz*sx,cy*cz*cx-sy*sz*sx)
    }
    override fun rotate(name:String,yaw:Float,roll:Float,pitch:Float,height:Float) {
        val tr=joints[name] ?: return
        tr.quaternion=orientation(yaw,roll,pitch)
        if (name=="Jet") tr.scaleVector=Vector3(sqrt(height),height,sqrt(height))
        if (name.startsWith("Eye")) tr.scaleVector=Vector3(1f,height,1f)
    }
    private var lastPrint=-5000L
    private fun Entity.visible(flag:Boolean) { if(selfEnabled!=flag) enabled=flag }

    private fun Entity.place(x:Float,y:Float,z:Float,s:Float,yaw:Float=0f,roll:Float=0f,
                             tall:Float=1f,face:Boolean=false,pitch:Float=0f) {
        visible(s>.002f)
        if(s<=.002f) return
        val tx=transforms.getOrPut(id) {
            components[TransformComponent::class.java] ?: TransformComponent().also {components.set(it)}
        }
        tx.position=Vector3(x,y,z)
        tx.scaleVector=Vector3(s,s*tall,s)
        // View-oriented density samples receive their orientation from the PICO compositor.
        if(!face) tx.quaternion=orientation(yaw,roll,pitch)
    }

    private fun Entity.spark(x:Float,y:Float,z:Float,s:Float) {
        val dy=y-.53f
        val factor=.97f / max(.97f,sqrt(x*x+dy*dy+z*z))
        place(x*factor,.53f+dy*factor,z*factor,s)
    }

    private fun fade(v:Float):Float {
        val u=v.coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    private fun clearVisitors() {
        footlight.visible(false)
        packThroughDoor(null)
        extraPhase=0f
        lastPose=0L
        for(name in names) if(name!="prism") actors.getValue(name).visible(false)
        sparks.forEach { it.visible(false) }
        started=-1L
        drop=-1L
        impulse=-9000L
    }

    fun breeze(time:Long,direction:Float) {
        if(time-gust<140) return
        gust=time
        wind=direction
        if(time-lastPrint>1000) {
            android.util.Log.i("Solstice","Cloud gust")
            lastPrint=time
        }
    }

    fun play(time:Long) {
        if(season<0) return
        if(started<0) next=time
        else {
            impulse=time
            if(season==0 && time-started in 650L..8950L) release(time)
            android.util.Log.i("Solstice","Visitor response season=$season")
        }
    }

    private fun release(time:Long) {
        drop=time
        giftX=lastX
        giftY=lastY-.051f
        giftZ=lastZ
    }

    private fun drift(time:Long, strength:Float) {
        val t=(time%600000L)*.001f
        val age=(time-gust)*.001f
        val visitAge=(time-started)*.001f
        val parting=if(started>=0) fade(visitAge/.73f)*fade((11.4f-visitAge)/1.7f) else 0f
        val delta=((time-lastWind)*.001f).coerceIn(0f,.08f)
        lastWind=time
        draft+=((if(age<.59f) 1f else 0f)-draft)*(1-exp(-delta*(if(age<.59f) 6f else 1.35f)))
        val windUp=draft
        clouds.forEachIndexed { i,m ->
            val side=if(i%2==0) 1f else -1f
            val phase=i*2.39996f
            val angle=side*(.82f+parting*.72f)+.58f*sin(.32f*t)+.45f*cos(phase)+wind*windUp*(.77f+.68f*sin(phase))
            val ring=.435f+.085f*sin(phase*1.71f+t*.21f)
            val y=1.174f+.037f*sin(phase*2.63f)+.052f*sin(.29f*t+side)+.091f*windUp*cos(phase)
            val r=(.097f+.045f*cos(phase*.91f))*(1f-.88f*windUp)*(.7f+.3f*strength)*(1f-.62f*parting)
            m.place(ring*sin(angle),y,-ring*cos(angle),r,tall=.85f,face=true)
        }
    }

    fun frame(time:Long,index:Int,changing:Boolean,strength:Float) {
        drift(time,strength)
        if(changing) {
            if(season>=0) {
                clearVisitors()
                actors.getValue("prism").visible(false)
                season=-1
            }
            return
        }
        if(index!=season) {
            clearVisitors()
            season=index
            actors.getValue("prism").visible(true)
            next=time+Random.nextLong(4100L,7000L)
        }
        if (sample>=0) started=time-sample
        if(started<0) {
            if(time<next) return
            started=time
            android.util.Log.i("Solstice","Visit season=$season")
        }
        val t=(time-started)*.001f
        val age=(time-impulse)*.001f
        val boost=fade(age/.26f)*exp(-1.52f*age)
        val elapsed=((time-lastPose)*.001f).coerceIn(0f,.08f)
        lastPose=time
        extraPhase+=elapsed*boost*11f
        val body=actors.getValue(visitors[season])
        val p=Choreography.flight(season,t,boost)
        // The guest starts inside the other world and is clipped to the aperture.
        // Both parents are identity transforms. Detach only after clearing the rim.
        packThroughDoor(if(season!=0 && t<3.05f) body else null)
        body.place(p.x,p.y,p.z,p.scale,p.yaw,p.roll,pitch=p.pitch)
        // A small moving bounce follows the subject. It is disabled for the empty sky.
        val lightUp=fade(p.scale*2f)*if(season==0) 1f else fade((t-1.85f)/.52f)
        footlight.place(p.x+.086f,p.y+.098f,p.z+.21f,if(lightUp>.002f) 1f else 0f)
        if(p.scale>.002f) Choreography.animate(season,t,boost,extraPhase,this)
        if(season==0) fly(time,t,p) else portal(t,boost,p)
        val tail=if(season==0) 12f else 11.4f
        if(t>=tail) {
            clearVisitors()
            next=time+Random.nextLong(12000L,23500L)
        }
    }

    private fun fly(time:Long,t:Float,pose:Choreography.Flight) {
        val angle=pose.yaw
        val scale=pose.scale
        lastX=pose.x
        lastY=pose.y
        lastZ=pose.z
        if(drop<0 && t>1.25f) release(time)
        if(drop>=0) {
            val q=(time-drop)*.001f
            val a=min(1f,q/.96f)
            val x=giftX*(1-a)-.169f*a
            val z=giftZ*(1-a)+.482f*a
            val h=giftY+(.112f-giftY)*a*a+.067f*abs(sin((q-.96f)*12f))*exp(-4f*max(0f,q-.96f))*if(q>.96f) 1f else 0f
            actors.getValue("parcel").place(x,h,z,fade((12f-t)/.8f),a*5f)
        }
        sparks.forEachIndexed { i,m ->
            val delay=(i+1)*.011f
            val p=angle-delay
            m.spark(.536f*sin(p)+.016f*sin(i*9f),1.034f+.078f*cos(2*p)+.025f*sin(i*3.8f),
                .462f*cos(p),scale*(1-delay)*(.7f+.55f*sin(i*3.75f+t*8)))
        }
    }

    private fun portal(t:Float,boost:Float,p:Choreography.Flight) {
        val gate=Choreography.aperture(t)
        val gx=Choreography.GX; val gy=Choreography.GY; val gz=Choreography.GZ
        actors.getValue(gates[season]).place(gx,gy,gz,if(gate>.002f) 1f else 0f)
        actors.getValue("oculus").place(gx,gy,gz,gate)
        actors.getValue("vortex").place(gx,gy,gz,gate,roll=-t*2.84f)
        val x=p.x; val y=p.y; val z=p.z; val scale=p.scale
        sparks.forEachIndexed { i,m ->
            val u=(i*.618034f+t*.58f)%1f
            val theta=i*2.399963f-t*2.1f
            val r=.18f+.12f*u+.156f*boost
            if(t<4.75f) {
                m.spark(gx+r*cos(theta)*gate,gy+r*sin(theta)*gate,gz+.068f+u*.122f,gate*(1-u))
            } else {
                val d=.06f+.129f*u+.085f*boost
                val dy=when(season) {
                    1 -> d*cos(theta)
                    2 -> (.16f+.12f*boost)*u
                    else -> -(.85f+.23f*boost)*u
                }
                m.spark(x+sin(theta)*d,y+dy,z+cos(theta)*d,scale*(.4f+boost+u)*sin(u*3.14159f))
            }
        }
    }
}
