package studio.solstice.globe

import android.util.Log
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.*
import kotlin.math.*

/** Counter-rotate only the local orbit carrier. Scale and tabletop contact stay
 * under the same pivot as the crystal. Positions in the source GLB encode
 * optical spacing from the type layout, in radius units. */
internal class Orbit {
    private class Glyph(val ordinal:Int,val transform:TransformComponent,val material:PhysicallyBasedMaterial) {
        val station=transform.position.x
    }
    private class Line(val brand:Boolean) {
        val glyphs=mutableListOf<Glyph>()
        val contour=CutPass()
        var previous=-1f
        fun frame(t:Float,season:Int) {
            val cut=OrbitPath.cut(t,brand)
            contour.draw(season,cut,3f)
            val threshold=Radiance.threshold(cut)
            for(glyph in glyphs) {
                if(previous!=cut) glyph.material.setOpacityThreshold(threshold)
                if(cut>=1f) continue
                val p=OrbitPath.at(t,brand,glyph.ordinal,glyph.station)
                val sy=sin(p.yaw*.5f)
                val cy=cos(p.yaw*.5f)
                val cz=cos(p.bank*.5f)
                val sz=sin(p.bank*.5f)
                glyph.transform.apply {
                    position=Vector3(p.x,p.y,p.z)
                    scaleVector=Vector3(p.scale,p.scale,p.scale)
                    quaternion=Quat(sy*sz,sy*cz,cy*sz,cy*cz)
                }
            }
            previous=cut
        }
    }

    private val lines=listOf(Line(false),Line(true))
    private lateinit var stage:Entity
    private lateinit var carrier:TransformComponent
    private lateinit var flash:PhysicallyBasedMaterial
    private var grains=listOf<TransformComponent>()
    private lateinit var scatter:Entity
    private var start=-1L
    private var inspectAt=-1L
    val playing get()=start>=0L
    fun register(name:String,part:Entity,model:ModelComponent) {
        val group=if(name[5]=='B')1 else 0
        val n=name.takeLast(2).toInt()
        val tr=part.components[TransformComponent::class.java] ?: TransformComponent().also { part.components.set(it) }
        val material=model.materials[0] as PhysicallyBasedMaterial
        material.setEmissiveColor(when {
            group==0 -> Color4(.87f,.81f,.73f,1f)
            n==0 -> Color4(.49f,.98f,1.36f,1f)
            else -> Color4(.81f,.89f,.95f,1f)
        })
        part.components.set(EnvironmentLightingSettingsComponent(2.5f))
        lines[group].glyphs.add(Glyph(n,tr,material))
        lines[group].contour.register(part,model.mesh)
    }

    fun mount(entity:Entity,mesh:MeshResource,material:PhysicallyBasedMaterial,bench:OpticalBench?) {
        stage=entity
        carrier=requireNotNull(stage.components[TransformComponent::class.java])
        stage.enabled=false
        flash=material
        flash.setBaseColor(Color4(.835f,.737f,.465f,1f))
        scatter=Entity()
        check(stage.addChild(scatter))
        grains=List(94) {
            val particle=ModelEntity(mesh,flash)
            check(scatter.addChild(particle))
            particle.components[TransformComponent::class.java] ?: TransformComponent().also { particle.components.set(it) }
        }
        for (line in lines) {
            line.contour.bind(bench)
            Log.i("Solstice","Letter spacing "+line.glyphs.map { (it.station*1000).roundToInt() })
        }
    }

    fun play(time:Long,at:Long=-1L) {
        start=time
        inspectAt=at
    }

    fun frame(time:Long,motion:GlobeMotion,season:Int) {
        if(!playing || !::stage.isInitialized) return
        val t=(if(inspectAt>=0) inspectAt else time-start)*.001f
        if(t>=OrbitPath.LENGTH) {
            stage.enabled=false
            start=-1L
            return
        }
        carrier.quaternion=Quat(-motion.x,-motion.y,-motion.z,motion.w)
        for (line in lines) line.frame(t,season)
        val size=OrbitPath.strength(t)
        if(scatter.selfEnabled!=(size>.001f)) scatter.enabled=size>.001f
        if(size>.001f) {
            flash.setEmissiveColor(Radiance.flare(season,season,0f,3.1f))
            val wave=when {
                t<3f -> 1.3f*(1-OrbitPath.ramp(t,.04f,1.9f))
                t<10f -> 1.56f*(OrbitPath.ramp(t,6.54f,8.33f)-.5f)
                else -> 1.9f*(OrbitPath.ramp(t,14.68f,16.21f)-.5f)
            }
            val a=OrbitPath.orbit(t)
            grains.forEachIndexed { i,tr ->
                val u=(i*.61803f+t*.945f)%1f
                val phi=2.39996f*i+t*4.5f
                val angle=a+wave+u*.55f*sin(phi)-.29f*u
                val r=1.115f+.128f*u*cos(phi)
                val y=.084f+.119f*sin(angle)+.13f*cos(i*1.57f)+u*.342f*sin(i*87.3f)+.195f*u
                tr.position=Vector3(r*sin(angle),y+.45f*wave*(if(t<3f)1f else 0f),r*cos(angle))
                val s=max(.004f,size*sin(3.14159265f*u)*(.39f+.092f*(i%7)))
                tr.scaleVector=Vector3(s,s,s)
            }
        }
        if(!stage.selfEnabled)stage.enabled=true
    }
}
