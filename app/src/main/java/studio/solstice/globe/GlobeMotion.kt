package studio.solstice.globe

import kotlin.math.*

/** World-space incremental rotations about the optical centre of the crystal. */
internal class GlobeMotion {
    var radius = .26f
        private set
    var x = 0f; private set
    var y = 0f; private set
    var z = 0f; private set
    var w = 1f; private set

    fun apply(horizontal: Float, scale: Float, degrees: Float, ax: Float, ay: Float, az: Float, dual: Boolean) {
        if (dual) {
            if (scale.isFinite() && scale>0) radius = (radius * scale).coerceIn(.135f,.337f)
            rotate(degrees * (PI / 180).toFloat(),ax,ay,az)
        } else {
            rotate(horizontal,0f,1f,0f)
        }
    }

    companion object {
        const val VOLUME = .91f
        const val FLOOR_EPSILON = .0015f
    }

    // The support function of the turned brass foot. Project the lower rings
    // and the sphere onto gravity instead of assuming an upright ornament.
    val centerY: Float get() {
        val up=(1f-2f*(x*x+z*z)).coerceIn(-1f,1f)
        val side=sqrt(max(0f,1f-up*up))
        val lip=.986f*up+.869f*side+.021f
        val heel=.962f*up+.847f*side+.049f
        val guide=.937f*up+.921f*side+.059f
        val support=max(max(1f,lip),max(heel,guide))
        return -VOLUME*.5f+FLOOR_EPSILON+support*radius
    }

    // Unit-sphere projection of the local sky axis into the SpatialView.
    // Pointer depths are measured from the back plane of the volume, in pixels.
    fun skyHeight(px:Float,py:Float,pz:Float,extent:Int): Float {
        if(extent<=0 || !px.isFinite() || !py.isFinite()) return -1f
        val factor=VOLUME/radius
        val ux=(px/extent-.5f)*factor
        val uy=(.5f-py/extent)*factor-centerY/radius
        val uz=if(pz.isFinite() && pz>0f) ((pz/extent-.5f)*factor).coerceIn(-1f,1f) else 0f
        return 2*(x*y-z*w)*ux+(1-2*(x*x+z*z))*uy+2*(y*z+x*w)*uz
    }

    private fun rotate(radians: Float, ax: Float, ay: Float, az: Float) {
        val length = sqrt(ax*ax+ay*ay+az*az)
        if (!radians.isFinite() || !length.isFinite() || length<.00001f) return
        val s = sin(radians*.5f)/length
        val c = cos(radians*.5f)
        val a=ax*s; val b=ay*s; val d=az*s
        val nx=c*x+a*w+b*z-d*y
        val ny=c*y-a*z+b*w+d*x
        val nz=c*z+a*y-b*x+d*w
        val nw=c*w-a*x-b*y-d*z
        val norm=sqrt(nx*nx+ny*ny+nz*nz+nw*nw)
        x=nx/norm; y=ny/norm; z=nz/norm; w=nw/norm
    }
}
