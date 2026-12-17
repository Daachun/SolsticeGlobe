package studio.solstice.globe

import kotlin.math.*

/** The simulator, offline swept bounds test and the live scene share these curves.
 * All distances are in globe radii, all angles in radians. */
internal object Choreography {
    const val GX = -.081f
    const val GY = 1.188f
    const val GZ = .084f
    private const val TAU = 6.283185307f

    data class Flight(val x: Float, val y: Float, val z: Float, val scale: Float,
                      val yaw: Float=0f, val roll: Float=0f, val pitch: Float=0f)
    fun interface Rig {
        fun rotate(name: String, yaw: Float, roll: Float, pitch: Float, height: Float)
    }
    val joints = listOf(
        "Santa","SantaHead","MittenL","MittenR","Deer","DeerTail","DeerHead",
        "ForeL","ForeShinL","RearL","RearShinL","ForeR","ForeShinR","RearR","RearShinR",
        "ForewingL","ForewingR","HindwingL","HindwingR","FeelerL","FeelerR",
        "TailStock","Flukes","FinL","FinR","Jet",
        "OwlHead","EyeL","EyeR","Fan","ArmL","ArmR","PrimariesL","PrimariesR")

    fun fade(v: Float): Float {
        val u=v.coerceIn(0f,1f)
        return u*u*(3f-2f*u)
    }

    fun aperture(t: Float) = 1.085f*fade(t/.94f)*fade((5.25f-t)/1.33f)

    fun flight(index:Int,t:Float,boost:Float): Flight {
        if(index==0) {
            val a=1.5f*TAU*(t/9.5f).coerceIn(0f,1f)-TAU*.25f
            val scale=.875f*fade(t/.76f)*fade((9.5f-t)/.86f)
            val pitch=-.075f*sin(2*a)+.041f*cos(4*t)
            return Flight(.503f*sin(a),1.045f+.078f*cos(2*a)+.014f*sin(t*5),.45f*cos(a),
                scale,a,pitch,-.107f+.048f*cos(2*a))
        }
        val p=(t-1.24f).coerceAtLeast(0f)
        val swim=fade(p/1.67f)
        val travel=(p-1.67f).coerceAtLeast(0f)
        val a=travel*.919f
        val approach=if(index==1) boost*1.04f else 0f
        val x=((GX+.012f*sin(t*4))*(1-swim)+.402f*sin(a)*swim)*(1-approach)
        val z=((GZ-.345f)*(1-swim)+.444f*cos(a)*swim)*(1-approach)+approach*.485f
        val scale=(.49f+.51f*swim)*fade(p/.45f)*fade((11.4f-t)/1.2f)
        val y=GY+swim*(.054f*sin(t*2.51f)-.113f+.068f*boost)
        return when(index) {
            1 -> Flight(x,y+.018f*sin(8*t),z,1.125f*scale,.33f*cos(a)*swim,
                -.22f*cos(a)+.12f*sin(5*t),.12f*sin(a*2))
            2 -> Flight(x,y,z,.86f*scale,a-(1-swim)*TAU*.25f,
                .17f*cos(t*2.51f)+boost*.21f,-.11f*sin(a))
            else -> Flight(x,y,z,.83f*scale,.54f*cos(a)*swim,
                -.17f*cos(a)*swim,.07f*sin(t*2.51f))
        }
    }

    // Integration of an impulse, continuous at the instant of the tap.
    // Velocity changes without jumping to a different wing position.
    fun animate(index:Int,t:Float,boost:Float,phase:Float,rig:Rig) {
        when(index) {
            0 -> {
                val stride=t*9.83f
                val wave=fade((t-1.2f)/.55f)*fade((4.7f-t)/.6f)+.79f*boost
                rig.rotate("Deer",0f,.055f*sin(stride),.028f*cos(stride),1f)
                rig.rotate("DeerHead",-.23f+.21f*sin(t*2.37f),.076f*cos(stride-.67f),0f,1f)
                rig.rotate("DeerTail",.23f*sin(t*6.1f),.16f*sin(stride+.37f),0f,1f)
                rig.rotate("Santa",0f,.036f*sin(5*t),.064f*sin(2*t),1f)
                rig.rotate("SantaHead",-.84f+.19f*sin(1.59f*t),.07f*sin(stride+.4f),0f,1f)
                rig.rotate("MittenR",-.05f*wave,wave*(.28f+.24f*sin(10.8f*t)),-.34f*wave,1f)
                rig.rotate("MittenL",0f,.047f*cos(stride),0f,1f)
                for(i in 0..1) {
                    val step=stride+i*1.34f
                    val back=step+2.48f
                    rig.rotate(if(i==0)"ForeL" else "ForeR",0f,.65f*sin(step)-.14f,0f,1f)
                    rig.rotate(if(i==0)"ForeShinL" else "ForeShinR",0f,-.69f+.58f*sin(step-1.06f),0f,1f)
                    rig.rotate(if(i==0)"RearL" else "RearR",0f,.58f*sin(back)+.14f,0f,1f)
                    rig.rotate(if(i==0)"RearShinL" else "RearShinR",0f,.39f+.52f*sin(back-1.14f),0f,1f)
                }
            }
            1 -> {
                val cycle=t*13.9f+.32f*sin(t*3.2f)+phase
                val glide=1f-.62f*fade((cos(t*2.44f)-.64f)*3f)
                for(i in 0..1) {
                    val d=2f*i-1f
                    val stroke=cycle+d*.052f
                    val flex=.61f+glide*(.68f*sin(stroke)+.08f*sin(stroke*2))
                    rig.rotate(if(i==0)"ForewingL" else "ForewingR",d*flex,d*.055f*sin(stroke),0f,1f)
                    rig.rotate(if(i==0)"HindwingL" else "HindwingR",d*(.5f+.57f*glide*sin(stroke-.54f)),
                        -d*.07f*cos(stroke),0f,1f)
                    rig.rotate(if(i==0)"FeelerL" else "FeelerR",0f,.12f*d*sin(stroke*.41f),.08f*sin(stroke),1f)
                }
            }
            2 -> {
                val beat=t*4.87f+phase*.44f
                val pulse=.42f+.14f*boost
                rig.rotate("TailStock",.08f*sin(beat+.7f),pulse*sin(beat),0f,1f)
                rig.rotate("Flukes",0f,.48f*sin(beat-1.1f),.056f*sin(beat),1f)
                rig.rotate("FinL",-.085f*sin(t*2),.105f*cos(beat),.4f*sin(beat*.5f),1f)
                rig.rotate("FinR",.085f*sin(t*2),.105f*cos(beat),-.4f*sin(beat*.5f),1f)
                val mist=fade((sin(t*2.51f)-.24f)/.56f)
                rig.rotate("Jet",t*1.42f,0f,0f,(mist+boost*1.4f).coerceIn(.003f,1.3f))
            }
            else -> {
                val step=t*7.26f+phase
                val flap=.94f-.78f*fade((sin(t*2.17f)-.41f)*2.14f)
                val blink=1f-.974f*(exp(-((t-3.57f)*19f).pow(2))+exp(-((t-7.2f)*19f).pow(2)))
                rig.rotate("OwlHead",.51f*sin(t*1.26f)-.17f,.13f*cos(2.52f*t),.063f*sin(step-.24f),1f)
                rig.rotate("Fan",.22f*sin(t*2.3f),.1f*sin(t*3f),.18f*cos(step),1f)
                for(i in 0..1) {
                    val d=2f*i-1f
                    rig.rotate(if(i==0)"EyeL" else "EyeR",0f,0f,0f,blink)
                    rig.rotate(if(i==0)"ArmL" else "ArmR",.08f*d,d*(.28f+flap*.71f*sin(step)),0f,1f)
                    rig.rotate(if(i==0)"PrimariesL" else "PrimariesR",.15f*d*cos(step),
                        d*(-.12f+flap*.51f*sin(step-.96f)),.1f*sin(step),1f)
                }
            }
        }
    }
}
