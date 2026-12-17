package studio.solstice.globe

import kotlin.math.*

/** Seconds and globe radii. The ring runs independently of a user's grip.
 * Sine easing joins every turn at zero velocity. */
internal object OrbitPath {
    const val LENGTH=16.5f
    private const val TURN=6.2831853f
    private const val R=1.108f
    data class Pose(val x:Float,val y:Float,val z:Float,val yaw:Float,val bank:Float,val scale:Float)
    fun ramp(t:Float,a:Float,b:Float):Float {
        val u=((t-a)/(b-a)).coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    fun cut(t:Float,brand:Boolean):Float =
        if(brand) 1f-ramp(t,6.47f,8.23f)+ramp(t,14.57f,16.38f)
        else ramp(t,6.34f,8.13f)

    fun orbit(t:Float):Float {
        return .22f-.42f*ramp(t,1.47f,3.23f) -
            (TURN-.40f)*ramp(t,3.12f,6.22f) -
            .39f*ramp(t,6.12f,9.77f) -
            (TURN-.36f)*ramp(t,9.56f,12.96f) -
            .36f*ramp(t,12.87f,15.63f)
    }

    fun at(t:Float,brand:Boolean,index:Int,station:Float):Pose {
        val u=if(brand) 1f else ramp(t,.058f*index,.058f*index+1.33f)
        val arrival=1f-u
        val angle=orbit(t)+station/(R*1.045f)
        val a=angle+arrival*(1.397f-angle+station*.113f)
        val w=sin(a)
        val crest=sin(u*3.14159265f)
        val radius=R+arrival*.074f+crest*.025f
        val y=.042f+.097f*w+.026f*sin(t*1.68f+.72f*station)+
            .58f*crest+.031f*arrival*index+.15f*arrival
        val scale=(.052f+.948f*u+.15f*crest)*
            (if(brand) 1f+.028f*sin(t*2.8f)*ramp(t,7.2f,8.4f) else 1f)
        val c=cos(a)
        // Ease the front arc into an ellipse so end glyphs remain legible at arm's length.
        val front=.5f+.5f*tanh(4f*c)
        return Pose(radius*w*(1f+.094f*c*front),y,radius*(c+.184f*w*w*front),
            a-.43f*w-arrival*1.08f, .105f*cos(a)+arrival*.41f, scale)
    }

    fun strength(t:Float):Float = max(
        ramp(t,.08f,.61f)*(1f-ramp(t,1.24f,2.08f))*.65f,
        max(ramp(t,6.21f,6.98f)*(1f-ramp(t,7.94f,8.85f)),
            ramp(t,14.55f,15.12f)*(1f-ramp(t,15.87f,16.44f)))
    )
}
