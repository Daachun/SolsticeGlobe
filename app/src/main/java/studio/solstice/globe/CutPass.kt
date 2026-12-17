package studio.solstice.globe

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.ShaderGraphMaterial
import com.pico.spatial.core.math.Color3
import com.pico.spatial.core.math.Color4
import kotlin.math.min

/** Linear HDR radiance. The same palette lights the mesh contour and the liberated grains. */
internal object Radiance {
    private val hue=arrayOf(
        floatArrayOf(.084f,.51f,1f),
        floatArrayOf(1f,.151f,.279f),
        floatArrayOf(1f,.685f,.051f),
        floatArrayOf(1f,.167f,.012f)
    )
    fun edge(season:Int,gain:Float)=hue[season].let { Color3(it[0]*gain,it[1]*gain,it[2]*gain) }
    fun flare(a:Int,b:Int,u:Float,gain:Float):Color4 {
        fun mix(i:Int)=(hue[a][i]*(1f-u)+hue[b][i]*u)*gain
        return Color4(mix(0),mix(1),mix(2),1f)
    }
    fun threshold(u:Float)=.012f+.976f*u.coerceIn(0f,1f)
}

/** No extra vertex buffers. Reuse each PBR batch's mesh in an unlit pass,
 * nested under the same joint. The pass is disabled outside the cut. */
internal class CutPass {
    private val sources=mutableListOf<Pair<Entity,MeshResource>>()
    private val contours=mutableListOf<ModelEntity>()
    private var shader:ShaderGraphMaterial?=null
    private var visible=false
    fun register(part:Entity,mesh:MeshResource) { sources.add(part to mesh) }
    fun bind(bench:OpticalBench?) {
        if(shader!=null || sources.isEmpty()) return
        val material=bench?.edge() ?: return
        shader=material
        for((part,mesh) in sources) {
            val shell=ModelEntity(mesh,material)
            shell.enabled=false
            check(part.addChild(shell))
            contours.add(shell)
        }
        sources.clear()
    }
    fun draw(season:Int,u:Float,gain:Float=1.67f) {
        val m=shader ?: return
        val w=(min(u,1f-u)*19f).coerceIn(0f,1f)
        val show=w>.03f
        if(show) {
            m.setParameter("Cut",Radiance.threshold(u))
            m.setParameter("Hue",Radiance.edge(season,gain*w))
        }
        if(visible!=show) {
            visible=show
            contours.forEach { it.enabled=visible }
        }
    }
}
