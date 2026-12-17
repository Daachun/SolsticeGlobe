package studio.solstice.globe

import android.content.*
import java.io.Closeable

internal object Bench {
    @Suppress("UNUSED_PARAMETER")
    fun bind(context: Context, receive: (String)->Unit): Closeable? = null
}
