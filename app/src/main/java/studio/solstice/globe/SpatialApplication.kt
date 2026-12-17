package studio.solstice.globe

import android.app.Application
import android.util.Log
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import androidx.compose.ui.unit.dp
import com.pico.spatial.ui.foundation.dsl.*
import com.pico.spatial.ui.platform.containers.LocalSpatialNavigator
import java.lang.ref.WeakReference
import com.pico.spatial.ui.foundation.gesture.*
import com.pico.spatial.ui.platform.stub.SpatialLaunchActivity
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

private const val TAG = "Solstice"

class LaunchActivity : SpatialLaunchActivity()

class SpatialApplication : Application() {
    internal var active: WeakReference<SpatialEntityTree>? = null

    override fun onCreate() {
        super.onCreate()
        launch {
            DefaultWindowContainer {
                PicoTheme { SceneVolume(this@SpatialApplication) }
            }
            WindowContainer(
                id = GUIDE_ID,
                form = Form.Planar,
                defaultSize = WindowContainerSize(width=740.dp, height=698.dp),
                enableMaterialBackground = false,
                placement = {
                    containers.firstOrNull { it.id != GUIDE_ID }?.let { Placement.right(it,32.dp) }
                        ?: Placement.none()
                }
            ) {
                PicoTheme { GuideWindow { active?.get()?.playSignature() } }
            }
        }
    }
}

@Composable
private fun SceneVolume(app:SpatialApplication) {
    val windows=LocalSpatialNavigator.current
    val context = LocalContext.current
    var runtime by remember { mutableStateOf<SpatialEntityTree?>(null) }
    var failure by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(runtime) {
        try {
            runtime?.warmSeasons()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.e(TAG, "Season loading failed", error)
            failure = error.message
        }
    }
    DisposableEffect(Unit) {
        onDispose {
            if (app.active?.get()===runtime) app.active=null
            runtime?.close()
        }
    }
    Box(Modifier.fillMaxSize()) {
        SpatialView(
            modifier = Modifier.fillMaxSize().pointerInput(context) {
                detectSpatialTapGesture(context = context, targetedToEntity = null) { tap ->
                    runtime?.tap(tap.targetEntity)
                }
            }.pointerInput(context) {
                detectSpatialTransformGesture(context, targetedToEntity = TargetEntity.any()) { value ->
                    val rot=value.rotation
                    runtime?.transform(value.dragAmount.x,value.dragAmount.y,value.scaleValue,rot.degree,
                        rot.axis.x,rot.axis.y,rot.axis.z)
                }
            }.pointerInput(context) {
                detectSpatialPointerEvent(context=context) { events ->
                    events.forEach { runtime?.pointer(it.targetedEntity,it.pressed,it.isDownEvent(),it.isUpEvent(),it.x,it.y,it.z,size.height) }
                    false
                }
            },
            initial = { content, _ ->
                val tree = SpatialEntityTree({ windows.openWindowContainer(GUIDE_ID,"usage") }) { selected ->
                    Log.i(TAG, "state=$selected")
                }
                var mounted = false
                try {
                    val scene = withContext(Dispatchers.IO) {
                        context.assets.open("scene.json").bufferedReader().use { SpatialScene.parse(it.readText()) }
                    }
                    tree.populate(scene)
                    Log.i(TAG, "Loaded '${scene.title}' winter / ${scene.nodes.size} anchors")
                    content.addEntity(tree.pivot)
                    tree.mounted(context)
                    app.active=WeakReference(tree)
                    runtime = tree
                    mounted = true
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (error: Exception) {
                    Log.e(TAG, "Cannot display scene", error)
                    failure = error.message ?: error.javaClass.simpleName
                } finally {
                    if (!mounted) tree.close()
                }
            },
        )
        failure?.let { Text(text = "Cannot display scene\n$it") }
    }
}
