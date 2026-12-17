package studio.solstice.globe

import com.pico.spatial.core.ecs.Entity
import com.pico.spatial.core.ecs.PortalCrossableComponent
import com.pico.spatial.core.ecs.PortalComponent
import com.pico.spatial.core.ecs.PortalWorldComponent
import com.pico.spatial.core.ecs.resource.PortalMaterial
import com.pico.spatial.core.ecs.PointLightComponent
import com.pico.spatial.core.ecs.EnvironmentLightingSettingsComponent
import com.pico.spatial.core.ecs.CollisionComponent
import com.pico.spatial.core.ecs.resource.PhysicsMaterialResource
import com.pico.spatial.core.ecs.resource.ShapeResource
import com.pico.spatial.core.ecs.InteractableComponent
import com.pico.spatial.core.ecs.LookAtComponent
import com.pico.spatial.core.ecs.ModelComponent
import com.pico.spatial.core.ecs.ModelEntity
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.ecs.resource.BlendingMode
import com.pico.spatial.core.ecs.resource.UnlitMaterial
import com.pico.spatial.core.ecs.resource.MaterialCullingMode
import com.pico.spatial.core.ecs.resource.MeshResource
import com.pico.spatial.core.ecs.resource.PhysicallyBasedMaterial
import com.pico.spatial.core.ecs.resource.Resource
import com.pico.spatial.core.math.Color4
import com.pico.spatial.core.math.Quat
import com.pico.spatial.core.math.Vector3
import java.io.Closeable
import kotlin.math.*


/** Owns one SpatialView's ECS tree. All entry points run on the Android main thread. */
internal class SpatialEntityTree(private val showGuide: () -> Unit, private val selectionChanged: (String?) -> Unit) : Closeable {
    val pivot = Entity()
    private val root = Entity()
    private var optics: OpticalBench? = null
    private lateinit var shell: ModelComponent
    private val high = mutableMapOf<Int,Entity>()

    private var bench: Closeable? = null
    fun mounted(context: android.content.Context) {
        bench = Bench.bind(context) { command ->
            val t=now()
            when(command.substringBefore(" ")) {
                "season" -> {
                    val i=command.substringAfter(" ").toInt()
                    if(i!=season && i in ready && !changing) startChange(i,t)
                }
                "spin" -> {
                    val desired=command.substringAfter(" ").toFloat()
                    motion.apply(desired-2f*atan2(motion.y,motion.w),1f,0f,0f,1f,0f,false)
                    updatePivot()
                }
                "guide" -> showGuide()
                "credit" -> orbit.play(t,command.substringAfter(" ","-1").toLong())
                "visit" -> pageant.play(t)
                "phase" -> pageant.inspect(command.substringAfter(" ").toLong())
                "lit" -> {
                    val w=command.substringAfter(" ").toFloat()
                    localLights.forEach { (a,b) -> a.intensity=b*w }
                }
                "scale" -> {
                    motion.apply(0f,command.substringAfter(" ").toFloat()/motion.radius,0f,0f,1f,0f,true)
                    updatePivot()
                }
                else -> optics?.adjust(command)
            }
        }
        if (::shell.isInitialized) {
            optics = OpticalBench(pivot, high).also { it.mount(shell); it.select(season) }
            contours[0].bind(optics)
        }
        orbit.mount(anchors.getValue("orbital"),shapes.getValue("fff899"),
            PhysicallyBasedMaterial.create().also(ownedResources::add),optics)
    }

    private val motion = GlobeMotion()
    private val orbit = Orbit()
    private val filigree = mutableListOf<PhysicallyBasedMaterial>()
    private var touchedAt = -1000L
    private var lastShine = 0f
    private var lastTransformLog = 0L
    private var dualAt = -1000L
    private val theatre = Entity()
    private val portalWorld = Entity()
    private lateinit var opening: MeshResource
    private val joints=mutableMapOf<String, TransformComponent>()
    private lateinit var cloudMesh: MeshResource
    private lateinit var cloudMaterial: UnlitMaterial
    private lateinit var pageant: Pageant
    private val floors = mutableMapOf<Int,PhysicallyBasedMaterial>()
    private val lensCovers = List(4) { mutableListOf<PhysicallyBasedMaterial>() }
    private val footlight=Entity()
    private var gustSign = 1f
    private fun updatePivot() {
        val r = motion.radius
        val tr = pivot.components[TransformComponent::class.java] ?: TransformComponent().also { pivot.components.set(it) }
        tr.position=Vector3(0f,motion.centerY,0f)
        tr.scaleVector=Vector3(r,r,r)
        tr.quaternion=Quat(motion.x,motion.y,motion.z,motion.w)
        // Let the caption key ride along the lower rail, always on the near side.
        val a=atan2(2f*(motion.x*motion.z-motion.w*motion.y),1f-2f*(motion.x*motion.x+motion.y*motion.y))
        anchors["guide"]?.pose(.898f*sin(a),-.407f,.898f*cos(a),1f,a)
    }

    fun transform(dx: Float, dy: Float, scale: Float, degrees: Float, ax: Float, ay: Float, az: Float) {
        val time=now()
        if (abs(scale-1f)>.00001f || abs(degrees)>.0001f) dualAt=time
        val dual=time-dualAt<120
        if(dual) travel=1000f
        if(!dual && downTarget!=null && travel<14f && abs(dx)<5f) return
        motion.apply((dx*.00256f*.26f/motion.radius).coerceIn(-.38f,.38f),scale,degrees,ax,ay,az,dual)
        updatePivot()
        touchedAt=time
        if (time-lastTransformLog>280) {
            lastTransformLog=time
            android.util.Log.i("Solstice","gesture dx=$dx dy=$dy dual=$dual r=${motion.radius} y=${motion.y} w=${motion.w}")
        }
    }

    private var downTarget: Entity?=null
    private var downAt=0L
    private var travel=0f
    private var fingerX=0f
    private var fingerY=0f

    fun pointer(target: Entity?, pressed: Boolean, down:Boolean, up:Boolean, viewX:Float, viewY: Float, viewZ:Float, height: Int) {
        if (down) {
            travel=0f
            downAt=now()
            downTarget=target
            fingerX=viewX
            fingerY=viewY
        }
        if(pressed && downTarget!=null) {
            travel=max(travel,hypot(viewX-fingerX,viewY-fingerY))
        }
        if (up) {
            val selected=downTarget
            downTarget=null
            if(travel<46f && now()-downAt<600 && now()-dualAt>180) tap(selected ?: target)
        }
        if (target==null) return
        if (pressed || hitIds[target.id]!=null) touchedAt=now()
        if (hitIds[target.id]=="glass" && motion.skyHeight(viewX,viewY,viewZ,height)>.36f && ::pageant.isInitialized) {
            if(pressed && abs(viewX-fingerX)>20f) gustSign=sign(viewX-fingerX)
            pageant.breeze(now(),gustSign)
        }
    }

    private fun shine(time: Long) {
        val v=(1f-(time-touchedAt-90L).coerceAtLeast(0L)/480f).coerceIn(0f,1f)
        if(abs(v-lastShine)<.001f) return
        lastShine=v
        filigree.forEach { it.setEmissiveColor(Color4(1.7f*v,.68f*v,.09f*v,1f)) }
    }
    private val ownedResources = mutableListOf<Resource>()
    private val hitIds = mutableMapOf<Long, String>()
    private val pendingModels = mutableListOf<SceneNode>()
    private val ready = mutableSetOf(0)
    private var requested = -1

    suspend fun warmSeasons() {
        while (pendingModels.isNotEmpty() && root.valid) {
            val idx=pendingModels.indexOfFirst { seasons.indexOf(it.id)==requested }.coerceAtLeast(0)
            val node = pendingModels.removeAt(idx)
            val visual=Entity.loadSuspend("asset://${(node.mesh as SceneMesh.Glb).path}")
            if (!root.valid) {
                visual.destroy()
                return
            }
            val plain=node.id
            val anchor = anchors.getValue(plain)
            finish(visual)
            attach(anchor,visual)
            val index = seasons.indexOf(plain)
            high[index]=visual
            contours[index].bind(optics)
            ready.add(index)
            android.util.Log.i("Solstice", "Ready: ${node.id}, masks=${masks[index].size}")
            if (requested==index) {
                requested=-1
                startChange(index,now())
            }
        }
    }

    suspend fun populate(scene: SpatialScene) {

        attach(pivot,root)
        attach(root,theatre)
        attach(theatre,portalWorld)
        portalWorld.setName("Beyond the seasons")
        portalWorld.components.set(PortalWorldComponent())
        updatePivot()
        for (node in scene.nodes) {
            val parent = when (node.id) {
                "orbital" -> pivot
                in Pageant.landscapes -> portalWorld
                in Pageant.names,"crystal" -> theatre
                else -> root
            }
            val anchor = Entity()
            attach(parent, anchor)
            anchors[node.id] = anchor
            anchor.setName(node.id)
            val rotation = node.rotation
            anchor.components.set(TransformComponent(node.position.vector(),
                Quat(rotation[0], rotation[1], rotation[2], rotation[3]), node.scale.vector()))
            if (seasons.indexOf(node.id)>0) {
                anchor.pose(0f,0f,0f,1f,seasons.indexOf(node.id)*HALF_PI)
                anchor.enabled=false
                pendingModels.add(node)
                continue
            }
            val visual = when (val mesh = node.mesh) {
                is SceneMesh.Box -> createBox(mesh)
                is SceneMesh.Glb -> {
                    try {
                        Entity.loadSuspend("asset://${mesh.path}")
                    } catch (cancelled: kotlinx.coroutines.CancellationException) {
                        throw cancelled
                    } catch (error: Exception) {
                        throw IllegalArgumentException("Could not load '${mesh.path}' for '${node.id}'", error)
                    }
                }
                null -> continue
            }
            attach(anchor, visual)
            if(node.id=="winter") high[0]=visual
            if(node.id in Pageant.names || node.id=="orbital") anchor.enabled=false
            finish(visual)
        }
        // The aperture and its target must be siblings. The renderer clips a
        // separate 3-D world to the actual circle, independently for each eye.
        anchors.getValue("oculus").enabled=false
        val aperture = ModelEntity(opening,PortalMaterial().also(ownedResources::add))
        attach(theatre,aperture)
        aperture.enabled=false
        aperture.components.set(PortalComponent(portalWorld,enable=true,doubleSide=true,
            allowClipping=true,allowEntityCrossing=true))
        anchors["oculus"]=aperture
        anchors.getValue("particles").enabled=false
        val fog = anchors.getValue("mist")
        fog.enabled = false
        repeat(9) {
            val puff = ModelEntity(mistMesh, mistMaterial)
            attach(anchors.getValue("winter"),puff)
            wisps.add(puff)
        }
        anchors.getValue("vapour").enabled=false
        val clouds=List(38) {
            ModelEntity(cloudMesh,cloudMaterial).also { slice ->
                attach(root,slice)
                slice.components.set(LookAtComponent().apply { setViewerAsTarget() })
            }
        }
        val sparkle=PhysicallyBasedMaterial.create().also(ownedResources::add)
        sparkle.setBaseColor(Color4(1f,.67f,.21f,1f))
        sparkle.setEmissiveColor(Color4(3.1f,1.32f,.23f,1f))
        val sparks=List(62) { ModelEntity(shapes.getValue("fff899"),sparkle).also { attach(theatre,it) } }
        attach(theatre,footlight)
        footlight.components.set(PointLightComponent(Color4(1f,.89f,.77f,1f),31f,.153f))
        footlight.enabled=false
        val crossing=Entity()
        attach(portalWorld,crossing)
        crossing.components.set(PortalCrossableComponent())
        android.util.Log.i("Solstice","Rig joints=${joints.size} missing=${Choreography.joints-joints.keys}")
        pageant=Pageant(anchors,clouds,sparks,joints,theatre,crossing,footlight)
        setupDial()
        prepare()
    }

    private fun attach(parent: Entity, child: Entity) {
        if (!parent.addChild(child)) {
            child.destroy()
            error("PICO ECS failed to attach child entity")
        }
    }

    private fun createBox(box: SceneMesh.Box): Entity {
        val rgba = box.color
        val blend = if (rgba[3] < 1f) BlendingMode.TRANSPARENT else BlendingMode.OPAQUE
        val material = PhysicallyBasedMaterial.create(blend).also(ownedResources::add)
        material.setBaseColor(Color4(linear(rgba[0]), linear(rgba[1]), linear(rgba[2]), rgba[3]))
        val mesh = MeshResource.createBox(size = box.size.vector()).also(ownedResources::add)
        return ModelEntity(mesh, material)
    }

    private fun finish(visual: Entity) {
        val queue = ArrayDeque<Entity>()
        queue.add(visual)
        while (queue.isNotEmpty()) {
            val part = queue.removeFirst()
            queue.addAll(part.getChildren())
            val joint=part.getName().orEmpty()
            if (joint in Choreography.joints) {
                joints[joint]=part.components[TransformComponent::class.java] ?:
                    TransformComponent().also { part.components.set(it) }
            }
            val model = part.components[ModelComponent::class.java] ?: continue
            // forge.py names each batch with a stable six-digit material suffix.
            val label = part.getName().orEmpty()

            part.components.set(EnvironmentLightingSettingsComponent(1f))
            val key = label.takeLast(6)
            val index = seasons.indexOfFirst { label.startsWith(it) }
            if (label.startsWith("OrbitA") || label.startsWith("OrbitB")) {
                orbit.register(label,part,model)
                continue
            }
            if (label.startsWith("key_")) {
                val slot=glyphColors.indexOf(key)
                if(slot>=0) enamels[slot]=model.materials[0] as PhysicallyBasedMaterial
            }
            if (label=="guidefce0a0") {
                (model.materials[0] as PhysicallyBasedMaterial).setEmissiveColor(Color4(1.36f,.78f,.26f,1f))
            }
            if (label=="atelierb97a34") (model.materials[0] as? PhysicallyBasedMaterial)?.let(filigree::add)
            if (Pageant.visitors.any { label.startsWith(it+"_") }) {
                // Soft key on the sculpted characters above the reach of the lanterns.
                part.components.set(EnvironmentLightingSettingsComponent(1.46f))
            }
            if (label.startsWith("oculus")) opening=model.mesh
            if (Pageant.landscapes.any { label.startsWith(it) }) {
                val original = model.materials[0] as? PhysicallyBasedMaterial
                val sky=UnlitMaterial.create(BlendingMode.OPAQUE).also(ownedResources::add)
                val c=key.toInt(16)
                fun band(shift:Int)=linear(((c shr shift) and 255)/255f)*1.15f
                sky.setBaseColor(Color4(band(16),band(8),band(0),1f))
                sky.setCullingMode(MaterialCullingMode.NONE)
                if (key=="effeff") original?.getBaseColorTexture()?.let { sky.setBaseColorTexture(it) }
                model.materials[0]=sky
            }
            if(label.startsWith("particles")) shapes[key]=model.mesh
            if (label.startsWith("vapour")) {
                cloudMesh=model.mesh
                cloudMaterial=UnlitMaterial.create(BlendingMode.FADE).also(ownedResources::add)
                cloudMaterial.setBaseColor(Color4(.82f,.92f,1f,1f))
                cloudMaterial.setOpacity(.36f)
                cloudMaterial.setDepthWrite(false)
                cloudMaterial.setCullingMode(MaterialCullingMode.NONE)
            }
            if (label.startsWith("prism") || key=="fde1a2") {
                val capsule=key=="fde1a2"
                val rgb=key.toInt(16)
                val mat=PhysicallyBasedMaterial.create(BlendingMode.TRANSPARENT).also(ownedResources::add)
                mat.setBaseColor(Color4(((rgb shr 16) and 255)/255f,((rgb shr 8) and 255)/255f,(rgb and 255)/255f,1f))
                mat.setMetallic(if(capsule) .11f else .41f)
                mat.setOpacity(if(capsule) .105f else .27f)
                mat.setRoughness(if(capsule) .082f else .036f)
                mat.setDepthWrite(false)
                mat.setEmissiveColor(when(key) {
                    "f9e6be" -> Color4(.42f,.111f,.012f,1f)
                    "c1ecff" -> Color4(.034f,.075f,.103f,1f)
                    "fde1a2" -> Color4(1.35f,.39f,.047f,1f)
                    else -> Color4(.16f,.045f,.073f,1f)
                })
                model.materials[0]=mat
                if(capsule && index>=0) lensCovers[index].add(mat)
            }
            if (key=="f0b275" || key=="ffc983") {
                val room=model.materials[0] as PhysicallyBasedMaterial
                room.setEmissiveColor(if(key=="ffc983") Color4(1.56f,.67f,.13f,1f) else Color4(2.08f,.74f,.17f,1f))
            }
            if (key in listOf("e2f6ff","92c553","599643","bd6527")) {
                val receivingSurface = model.materials[0] as PhysicallyBasedMaterial
                receivingSurface.setEmissiveColor(Color4(.44f,.32f,.235f,1f))
                if (index>=0) floors[index]=receivingSurface
            }
            if (label.startsWith("mist")) {
                val fog=UnlitMaterial.create(BlendingMode.ADD).also(ownedResources::add)
                fog.setCullingMode(MaterialCullingMode.NONE)
                fog.setDepthWrite(false)
                fog.setBaseColor(Color4(.87f,.91f,1f,1f))
                fog.setOpacity(.215f)
                mistMesh = model.mesh
                mistMaterial = fog
                for(i in 0 until model.materials.size) model.materials[i]=fog
            }
            if (label.startsWith("crystal")) {
                val inner=key=="b6ddee"
                val glass = PhysicallyBasedMaterial.create(if(inner) BlendingMode.FADE else BlendingMode.TRANSPARENT).also(ownedResources::add)
                glass.setDepthWrite(false)
                glass.setBaseColor(Color4(.19f,.40f,.56f,1f))
                glass.setRoughness(if(inner) .252f else .112f)
                glass.setOpacity(if(inner) .047f else .054f)
                if(key=="aff0ff") shell=model
                model.materials[0]=glass
            }
            if (key=="fff2bf" || key=="ffb33f") {
                val nodeIsSeason=index>=0
                val core=PhysicallyBasedMaterial.create(if(nodeIsSeason) BlendingMode.MASKED else BlendingMode.OPAQUE).also(ownedResources::add)
                core.setBaseColor(Color4(.68f,.194f,.028f,1f))
                core.setRoughness(.26f)
                core.setEmissiveColor(when {
                    key=="fff2bf" -> Color4(5.4f,2.14f,.44f,1f)
                    else -> Color4(1.52f,.424f,.047f,1f)
                })
                model.materials[0]=core
            }
            if (index>=0 && key!="fde1a2") {
                val mat=model.materials[0]
                if (mat is PhysicallyBasedMaterial) {
                    mat.setOpacityThreshold(.012f)
                    masks[index].add(mat)
                    contours[index].register(part,model.mesh)
                } else android.util.Log.w("Solstice","unsupported material $label: ${mat.javaClass}")
            }
        }
    }
    private val seasons = listOf("winter","spring","summer","autumn")
    private val anchors = mutableMapOf<String, Entity>()
    private var season = 0
    private var weather = true
    private var renderedSeason = -1
    private val shapes = mutableMapOf<String,MeshResource>()
    private val motifs = listOf("f1faff","fe84af","fff899","f87b14")
    private val motes = mutableListOf<ModelEntity>()
    private lateinit var tint: PhysicallyBasedMaterial
    private var start = 0L
    private lateinit var mistMesh: MeshResource
    private lateinit var mistMaterial: UnlitMaterial
    private val wisps = mutableListOf<Entity>()
    private val handler = android.os.Handler(android.os.Looper.getMainLooper())
    private fun now() = android.os.SystemClock.uptimeMillis()
    // Only cache components on entities owned for the full lifetime of this volume.
    private val transforms = mutableMapOf<Long, TransformComponent>()
    private fun Entity.pose(x: Float,y: Float,z: Float,r: Float=1f,a: Float=0f, spinParticle: Boolean=false) {
        val transform = transforms.getOrPut(id) {
            components[TransformComponent::class.java] ?: TransformComponent().also { components.set(it) }
        }
        transform.position=Vector3(x,y,z)
        transform.scaleVector=Vector3(r,r,r)
        if(this !is ModelEntity || this in wisps) transform.quaternion=Quat(0f,sin(a*.5f),0f,cos(a*.5f))
        else if (spinParticle) {
            val yaw=.46f*sin(a)
            val spin=.63f*a
            transform.quaternion=Quat(sin(yaw)*sin(spin),sin(yaw)*cos(spin),cos(yaw)*sin(spin),cos(yaw)*cos(spin))
        }
    }
    private val localLights = mutableListOf<Pair<PointLightComponent,Float>>()
    private lateinit var underlay: PhysicallyBasedMaterial

    private fun installLighting() {
        fun lantern(x: Float,y: Float,z: Float,power: Float,reach: Float) {
            val socket=Entity()
            attach(theatre,socket)
            socket.pose(x,y,z)
            val bulb=PointLightComponent(Color4(1f,.42f,.115f,1f),power,reach)
            socket.components.set(bulb)
            localLights.add(bulb to power)
        }
        for (s in listOf(-1f,1f)) {
            lantern(s*.251f,.267f,.678f,108f,.22f)
            lantern(s*.208f-.049f,.256f,.259f+s*.067f,44f,.193f)
        }
        lantern(-.45f,.66f,.315f,30f,.189f)

        // A quiet, shallow surface stays behind the noise cut while the terrain changes.
        val patch=MeshResource.createSphere(1f).also(ownedResources::add)
        underlay=PhysicallyBasedMaterial.create().also(ownedResources::add)
        underlay.setRoughness(.74f)
        val bank=ModelEntity(patch,underlay)
        attach(root,bank)
        bank.components.set(TransformComponent(Vector3(0f,-.007f,0f),Quat(0f,0f,0f,1f),Vector3(.834f,.065f,.834f)))
        ground(0,0,0f)
    }

    private val soils = listOf(
        floatArrayOf(.76f,.88f,1f),floatArrayOf(.28f,.51f,.104f),
        floatArrayOf(.13f,.32f,.07f),floatArrayOf(.44f,.17f,.04f))
    private fun ground(a:Int,b:Int,u:Float) {
        fun mix(i:Int) = soils[a][i]*(1f-u)+soils[b][i]*u
        underlay.setBaseColor(Color4(mix(0),mix(1),mix(2),1f))
    }

    private fun prepare() {
        installLighting()
        root.pose(0f,-.53f,0f)
        tint = PhysicallyBasedMaterial.create().also(ownedResources::add)
        val mesh = shapes.getValue(motifs[2])
        repeat(112) {
            val flake = ModelEntity(mesh,tint)
            attach(root,flake)
            motes.add(flake)
        }
        android.util.Log.i("Solstice","Mask counts ${masks.map { it.size }}")
        start = now()
        refresh()
        handler.post(frame)
    }
    private fun refresh() {
        if (renderedSeason != season) {
            updateSeason()
            renderedSeason = season
        }
        motes.forEach { it.enabled = weather }
        selectionChanged("${seasons[season]} weather=$weather ")
    }

    private fun updateSeason() {
        theatre.pose(0f,0f,0f,1f,season*HALF_PI)
        illuminate(0f)
        if (!changing) seasons.forEachIndexed { i,key -> anchors.getValue(key).enabled = i==season }
        val color = when(season) {
            0 -> Color4(.82f,.94f,1f,1f)
            1 -> Color4(1f,.32f,.56f,1f)
            2 -> Color4(1f,.91f,.14f,1f)
            else -> Color4(1f,.24f,.015f,1f)
        }
        tint.setBaseColor(color)
        tint.setEmissiveColor(color)
        motes.forEachIndexed { i, m ->
            val model = requireNotNull(m.components[ModelComponent::class.java])
            model.mesh=shapes.getValue(motifs[if(season==0 && i%5!=0) 2 else season])
        }
    }
    private val frame = object : Runnable {
        override fun run() {
            if (!root.valid) return
            val time=now()
            val t=(time-start)*.001f
            val strength = animateMechanism(time)
            if(season==0) wisps.forEachIndexed { i,puff ->
                val u=(i/9f+t*.31f)%1f
                val size=(.078f+.128f*u)*min(1f,5f*min(u,1-u))
                puff.pose(.316f+.102f*u+.026f*sin(t*2.2f+u*7),.955f+.381f*u,-.145f,max(.001f,size*strength),0f)
            }
            if (weather) motes.forEachIndexed { i,m ->
                val d=.12f+.67f*sqrt((i+.5f)/motes.size)
                val a=i*2.39996f+.16f*sin(t+i)+t*.103f
                val top=.53f+sqrt(.91f-d*d)
                val u=(i*.618034f+t*(.089f+.022f*(i%5)))%1f
                val y=if(season==2) .45f+.34f*sin(a+t+i) else top*(1-u)+.052f*u
                val flake = season==0 && i%5==0
                val base = if(flake) .88f+.12f*(i%4) else .48f+.15f*(i%6)
                val size=base*if(season==2) (.66f+.43f*sin(t*3+i)) else min(1f,12f*min(u,1-u))
                m.pose(d*sin(a),y,d*cos(a),max(.01f,size*strength),a+t*.81f,flake || season%2==1)
            }
            pageant.frame(time,season,changing,strength)
            orbit.frame(time,motion,season)
            val flux=(.48f+.08f*sin(t*1.13f+motion.y*6f))*(.32f+.68f*strength)
            floors[season]?.setEmissiveColor(Color4(flux,flux*.7f,flux*.53f,1f))
            shine(time)
            if (changing) optics?.select(fromSeason,toSeason) else optics?.select(season)
            optics?.frame(time,true,strength,time-lastTransformLog<350L)
            handler.postDelayed(this, max(1L,32L-(now()-time)))
        }
    }

    private val glyphColors=listOf("87e6ff","ff83ab","ffce43","ff7129")
    private val enamels=mutableMapOf<Int,PhysicallyBasedMaterial>()
    private fun illuminate(push:Float) {
        enamels.forEach { (i,m) ->
            val rgb=glyphColors[i].toInt(16)
            val intensity=(if (i==season) 1.72f else .36f)+(if (i==clicked) 1.46f*push else 0f)
            fun channel(shift:Int)=linear(((rgb shr shift) and 255)/255f)*intensity
            m.setEmissiveColor(Color4(channel(16),channel(8),channel(0),1f))
        }
    }
    private val contours=List(4){ CutPass() }
    private lateinit var ember:PhysicallyBasedMaterial
    private val masks = List(4) { mutableListOf<PhysicallyBasedMaterial>() }
    private val dust = mutableListOf<ModelEntity>()
    private var fromSeason = 0
    private var toSeason = 0
    private var changing = false
    private var clickedAt = -1000L
    private var clicked = -1
    private var lastTap = -1000L


    private fun setupDial() {
        val glass = Entity()
        attach(root,glass)
        glass.pose(0f,.53f,0f)
        glass.components.set(InteractableComponent())
        glass.components.set(CollisionComponent(
            collisionShape=listOf(ShapeResource.createSphere(.998f)),
            physicsMaterial=PhysicsMaterialResource()
        ))
        hitIds[glass.id]="glass"
        // A solid polygonal core stops rays from reaching keys on the far side.
        for (i in 0..7) {
            val shield=Entity()
            attach(root,shield)
            shield.pose(0f,-.235f,0f,1f,i*HALF_PI/4f)
            shield.components.set(InteractableComponent())
            shield.components.set(CollisionComponent(
                collisionShape=listOf(ShapeResource.createBox(Vector3(1.50f,.412f,.575f))),
                physicsMaterial=PhysicsMaterialResource()
            ))
        }

        val guide=anchors.getValue("guide")
        guide.components.set(InteractableComponent())
        guide.components.set(CollisionComponent(
            collisionShape=listOf(ShapeResource.createSphere(.078f)),
            physicsMaterial=PhysicsMaterialResource()
        ))
        hitIds[guide.id]="guide"
        android.util.Log.i("Solstice","Dial icons: ${enamels.keys}")
        for (i in seasons.indices) {
            val angle = i * HALF_PI
            val area = Entity()
            attach(root,area)
            area.pose(.84f*sin(angle),-.233f,.84f*cos(angle),1f,angle)
            area.components.set(InteractableComponent())
            area.components.set(CollisionComponent(
                collisionShape = listOf(ShapeResource.createSphere(.161f)),
                physicsMaterial = PhysicsMaterialResource()
            ))
            hitIds[area.id] = "key_"+seasons[i]
        }
        ember = PhysicallyBasedMaterial.create().also(ownedResources::add)
        ember.setBaseColor(Color4(1f,.62f,.25f,1f))
        ember.setEmissiveColor(Color4(3.6f,1.35f,.31f,1f))
        repeat(196) {
            val grain = ModelEntity(shapes.getValue("fff899"),ember)
            attach(root,grain)
            grain.enabled=false
            dust.add(grain)
        }
        positionKeys(0f)
    }

    private fun positionKeys(push: Float) {
        seasons.forEachIndexed { i,key ->
            val a = i*HALF_PI
            val r = .838f - if (i==clicked) .039f*push else 0f
            anchors.getValue("key_"+key).pose(r*sin(a),-.233f,r*cos(a),1f,a)
        }
    }

    private fun smooth(u: Float): Float {
        val x=u.coerceIn(0f,1f)
        return x*x*(3f-2f*x)
    }

    private fun cut(index: Int, amount: Float) {
        val threshold=Radiance.threshold(amount)
        masks[index].forEach { it.setOpacityThreshold(threshold) }
        contours[index].draw(index,amount)
        lensCovers[index].forEach { it.setOpacity(.105f*(1f-smooth(amount*2f))) }
    }

    private fun animateMechanism(time: Long): Float {
        if (clicked>=0) {
            val u=min(1f,(time-clickedAt)/375f)
            val push=sin(u*3.141593f)
            positionKeys(push)
            illuminate(push)
            if (u==1f) clicked=-1
        }
        if (!changing) return 1f
        val u=min(1f,(time-clickedAt)/CHANGE_MS)
        val out=smooth(u/.69f)
        val incoming=smooth((u-.31f)/.69f)
        cut(fromSeason,out)
        cut(toSeason,1f-incoming)
        if (u>=.5f && season!=toSeason) {
            season=toSeason
            updateSeason()
            renderedSeason=season
        }
        val next = anchors.getValue(seasons[toSeason])
        if (u>=.31f && !next.selfEnabled) next.enabled=true
        val old = anchors.getValue(seasons[fromSeason])
        if (u>=.69f && old.selfEnabled) old.enabled=false
        val envelope=sin(u*3.1415926f)
        ground(fromSeason,toSeason,smooth((u-.33f)*3f))
        localLights.forEach { (light,power) -> light.intensity=power*(1f-.82f*envelope) }
        ember.setEmissiveColor(Radiance.flare(fromSeason,toSeason,smooth((u-.3f)*2.5f),3.65f))
        dust.forEachIndexed { i,m ->
            val phi=i*2.39996f+u*6.8f+sin(i*3.79f)
            val edge=if(u<.5f) 1f-out else incoming
            val h=.048f+if (i%3==0) 1.22f*((i*.41347f+.68f*u)%1f)
                else (edge+.19f*sin(i*1.539f+u*10)).coerceIn(0f,1.17f)
            val radius=(.32f+.47f*(i%13)/12f)*sqrt(1f-(h-.53f).pow(2))
            m.pose(radius*sin(phi),h,radius*cos(phi),max(.01f,envelope*(1.03f+.58f*sin(i+u*17))))
        }
        if (u==1f) {
            changing=false
            dust.forEach { it.enabled=false }
            refresh()
        }
        return 1f-envelope
    }

    fun playSignature() {
        touchedAt=now()
        orbit.play(touchedAt)
        android.util.Log.i("Solstice","Signature accepted")
    }

    fun tap(target: Entity?) {
        var part=target
        while(part!=null && part.id !in hitIds) part=part.getParent()
        val hit=part?.let { hitIds[it.id] }
        android.util.Log.i("Solstice","press=$hit target=${target?.id}")
        if(hit==null) return
        val time=now()
        if (changing || time-lastTap<380) return
        lastTap=time
        handler.removeCallbacks(frame)
        handler.post(frame)
        if (hit=="guide") {
            showGuide()
            return
        }
        if (hit=="glass") {
            pageant.breeze(time,gustSign)
            pageant.play(time)
            gustSign=-gustSign
            touchedAt=time
            return
        }
        clicked=seasons.indexOf(hit.removePrefix("key_"))
        if(clicked<0) return
        clickedAt=time
        requested=-1
        if(clicked==season) {
            weather=!weather
            refresh()
            return
        }
        if (clicked !in ready) {
            requested=clicked
            return
        }
        startChange(clicked,time)
    }

    private fun startChange(index: Int,time: Long) {
        handler.removeCallbacks(frame)
        handler.post(frame)
        clickedAt=time
        fromSeason=season
        toSeason=index
        changing=true
        weather=true
        motes.forEach { it.enabled=true }
        dust.forEach { it.enabled=true }
        selectionChanged("dissolve ${seasons[fromSeason]} to ${seasons[toSeason]}")
    }

    companion object {
        const val HALF_PI=1.57079637f
        const val CHANGE_MS=3200f
    }

    override fun close() {
        handler.removeCallbacks(frame)
        bench?.close()
        if (pivot.valid) pivot.destroy()
        optics?.close()
        hitIds.clear()
        transforms.clear()
        ownedResources.asReversed().forEach { if (it.valid) it.close() }
        ownedResources.clear()
    }
}

private fun List<Float>.vector() = Vector3(this[0], this[1], this[2])

private fun linear(srgb: Float): Float =
    if (srgb <= 0.04045f) srgb / 12.92f else ((srgb + 0.055f) / 1.055f).pow(2.4f)