package studio.solstice.globe

import android.os.SystemClock
import android.util.Log
import com.pico.spatial.core.ecs.*
import com.pico.spatial.core.ecs.resource.*
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Vector2
import java.io.Closeable
import kotlin.math.tan

/** The system composer owns the shared-space framebuffer. Only capture this
 * globe's opaque subjects. Neither the shell nor other windows feed back. */
internal class OpticalBench(private val root: Entity, private val subjects: Map<Int, Entity>) : Closeable {
    private val resources = mutableListOf<Resource>()
    private var library: AssetBundle? = null
    private val eyes = mutableListOf<Eye>()
    private lateinit var lens: ShaderGraphMaterial
    private var closed = false
    private var active = false
    private var failed = false
    private var lastRender = -1000L
    private var primary = -1
    private var secondary = -1
    private var registered = false
    private var frameCount = 0
    private var statsSince = 0L
    private var latencySum = 0L
    private var strength = -1f
    private val hdr = TexturePixelFormat.RGBA16_FLOAT

    private fun material(name: String): ShaderGraphMaterial =
        ShaderGraphMaterial.loadFromAssetBundle(requireNotNull(library), "Scenes/Hi/Root/$name").also(resources::add)

    fun edge():ShaderGraphMaterial? {
        if(library==null) return null
        return try {
            material("Edge").also {
                it.setBlendingMode(BlendingMode.ADD)
                it.setDepthWrite(false)
                it.setDepthTest(true)
                it.setCullingMode(MaterialCullingMode.NONE)
                it.setParameter("Cut",0f)
                it.setParameter("Hue",Radiance.edge(0,1f))
            }
        } catch (e:Exception) {
            Log.w(TAG,"Edge pass unavailable",e)
            null
        }
    }

    private fun buffer(size: Int, label: String): TextureResource =
        TextureResource.createRenderTexture(RenderTextureDescriptor(size, size, hdr), label).also {
            it.toGlobal()
            resources.add(it)
        }

    fun mount(shell: ModelComponent) {
        try {
            library = AssetBundle.load("asset://optics.bundle")
            lens = material("Lens")
            lens.setBlendingMode(BlendingMode.TRANSPARENT)
            lens.setDepthWrite(false)
            lens.setDepthTest(true)
            lens.setParameter("Active", 0f)
            Log.i(TAG, "Lens graph ${lens.getParameterNames().joinToString()}")
            shell.materials[0] = lens
            check(TextureResource.isRenderTexturePixelFormatSupported(hdr))
            eyes.add(Eye("L", SceneCaptureCameraPoseMode.LEFT_EYE))
            eyes.add(Eye("R", SceneCaptureCameraPoseMode.RIGHT_EYE))
            val focal = .5f / tan(FOV * Math.PI.toFloat() / 360f)
            lens.setParameter("Projection", Vector2(-focal, -focal))
        } catch (e: Exception) {
            fail(e)
        }
    }

    private fun fail(e: Exception) {
        if (closed || failed) return
        failed = true
        Log.w(TAG, "Offscreen optics unavailable. Retaining primary glass shading.", e)
        if (active) lens.setParameter("Active", 0f)
        active = false
    }

    private inner class Eye(val side: String, pose: SceneCaptureCameraPoseMode) {
        val camera = Entity()
        private val processor = Entity().apply { check(root.addChild(this)) }
        private val settings = SceneCaptureComponent()
        private val source = buffer(SIZE, "Radiance$side")
        private val row = buffer(SIZE / 2, "Row$side")
        private val result = buffer(SIZE / 2, "Glare$side")
        private val x = material("BrightX")
        private val y = material("SoftY")
        fun select(first: Int, second: Int) {
            settings.clearRenderList()
            subjects[first]?.let { settings.addEntityToRenderList(it,true) }
            subjects[second]?.let { settings.addEntityToRenderList(it,true) }
            ready=false
        }
        var ready = false
        var busy = false
        var pendingSince = 0L
        init {
            settings.apply {
                cameraPoseMode = pose
                captureMode = SceneCaptureMode.MANUAL
                filterMode = SceneCaptureFilterMode.INCLUDE_RENDER_LIST_ONLY
                backgroundColor = Color4(0f,0f,0f,0f)
                useGlobalIBL = true
                shadowingEnabled = false
                postProcessing = PostProcessingConfig(false)
            }
            camera.components.set(TransformComponent())
            camera.components.set(settings)
            check(root.addChild(camera))
            check(settings.setColorRenderTarget(source)) { "Cannot bind $side HDR target" }
            settings.setPerspectiveCameraParameters(FOV,1f,.01f,12f)

            Log.i(TAG,"Capture ${settings.cameraPoseMode} ${settings.captureMode} subjects=${subjects.size} shaderX=${x.getParameterNames().toList()}")
            x.setDepthTest(false)
            x.setDepthWrite(false)
            y.setDepthTest(false)
            y.setDepthWrite(false)
            x.setParameter("Radiance",source)
            y.setParameter("Radiance",row)
            x.setParameter("Delta",Vector2(1.28f / SIZE,0f))
            y.setParameter("Delta",Vector2(0f,1.28f / SIZE))
            lens.setParameter("Field$side",source)
            lens.setParameter("Glare$side",result)
        }

        fun render(time: Long) {
            busy = true
            pendingSince = time
            camera.captureSceneOnce()

            check(processor.renderMaterialToTexture(x, row) { _, _, _ ->
                if (!closed && !failed) try {
                    check(processor.renderMaterialToTexture(y, result) { _, _, version ->
                        if (!closed && !failed) {
                            if (!ready) Log.i(TAG,"Rendered HDR $side X/Y version=$version latency=${SystemClock.uptimeMillis()-pendingSince}ms")
                            if (side=="R") {
                                val t=SystemClock.uptimeMillis()
                                if(statsSince==0L) statsSince=t
                                latencySum += t-pendingSince
                                if (++frameCount==120) {
                                    Log.i(TAG,"Optics 120 stereo updates in ${t-statsSince}ms, mean callback ${latencySum/frameCount}ms")
                                    frameCount=0; latencySum=0; statsSince=t
                                }
                            }
                            ready = true
                            busy = false
                        }
                    }) { "Vertical pass rejected" }
                } catch (e: Exception) { fail(e) }
            }) { "Horizontal pass rejected" }
        }
    }

    // SDK inclusion lists are snapshots of the child hierarchy. Rebind after
    // lazy loading, and never include inactive/low-detail models or the glass.
    fun select(first:Int, second:Int=-1) {
        if(primary!=first || secondary!=second) {
            primary=first
            secondary=second
            registered=false
        }
    }

    fun frame(time: Long, detailed: Boolean, power: Float, moving:Boolean=false) {
        if (closed || failed || eyes.size != 2) return
        try {
            if (detailed && !registered && eyes.none { it.busy } && primary in subjects) {
                eyes.forEach { it.select(primary,secondary) }
                registered=true
                Log.i(TAG,"Optical subjects $primary,$secondary")
            }
            val show = detailed && registered && eyes.all { it.ready }
            if (show != active) {
                active = show
                lens.setParameter("Active", if (show) 1f else 0f)
            }
            if (!detailed) {
                registered=false
                return
            }
            if (kotlin.math.abs(strength-power) > .018f) {
                strength = power
                lens.setParameter("Bloom", 10.4f * power)
                lens.setParameter("Lamp", .92f * power)
            }
            if (eyes.any { it.busy && time-it.pendingSince>15000 }) error("GPU pass timed out")
            if (!registered || time-lastRender<(if(moving) 28L else 60L) || eyes.any { it.busy }) return
            lastRender = time
            eyes.forEach { it.render(time) }
        } catch (e: Exception) { fail(e) }
    }

    fun adjust(command:String) {
        val a=command.split(' ')
        if (a.size<2) return
        when (a.size) {
            3 -> lens.setParameter(a[0], Vector2(a[1].toFloat(),a[2].toFloat()))
            else -> lens.setParameter(a[0], a[1].toFloat())
        }
    }

    override fun close() {
        closed = true
        resources.asReversed().forEach { if (it.valid) it.close() }
        resources.clear()
        library?.close()
    }

    private companion object {
        const val FOV = 105f
        const val SIZE = 512
        const val TAG = "Solstice"
    }
}
