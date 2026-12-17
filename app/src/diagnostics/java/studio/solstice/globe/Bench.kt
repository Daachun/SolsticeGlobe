package studio.solstice.globe

import android.content.*
import java.io.Closeable

internal object Bench {
    fun bind(context: Context, receive: (String)->Unit): Closeable {
        val observer = object: BroadcastReceiver() {
            override fun onReceive(ctx: Context, intent: Intent) {
                val msg = intent.getStringExtra("cmd")?.replace('_',' ') ?: return
                android.util.Log.i("Solstice","Bench $msg")
                runCatching { receive(msg) }.onFailure { android.util.Log.w("Solstice","Bench failed", it) }
            }
        }
        check(android.os.Build.MODEL=="swan_x86_64")
        context.registerReceiver(observer, IntentFilter("studio.solstice.globe.BENCH"),
            "android.permission.DUMP",null,Context.RECEIVER_EXPORTED)
        return Closeable { context.unregisterReceiver(observer) }
    }
}
