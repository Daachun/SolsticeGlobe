package studio.solstice.globe

import java.io.DataOutputStream
import java.io.File
import org.junit.Assert.*
import org.junit.Test
import kotlin.math.*

class ChoreographyTest {
    @Test fun eachGuestComesThroughTheAperture() {
        for (i in 1..3) {
            val samples=(0..150).map { Choreography.flight(i,1.3f+it*.01f,0f) }
            val entrance=samples.indexOfFirst { it.z>=Choreography.GZ }
            assertTrue(entrance in 1 until samples.lastIndex)
            assertTrue(abs(samples[entrance].x-Choreography.GX)<.085f)
            assertTrue(abs(samples[entrance].y-Choreography.GY)<.1f)
            assertTrue(Choreography.aperture(1.3f+entrance*.01f)>1f)
            assertTrue(Choreography.flight(i,3.05f,0f).z-Choreography.GZ > .29f)
        }
    }

    @Test fun exportArticulatedPoses() {
        // Float rows start with seconds, boost, flight pose, iris pose. The
        // offline GLB audit applies these rotations to the actual joint hierarchy.
        val dest=File("build/flight")
        dest.mkdirs()
        val labels=Choreography.joints
        File(dest,"links.txt").writeText(labels.joinToString("\n"))
        val indexByName=labels.withIndex().associate { (i,k) -> k to i }
        val seen=mutableSetOf<String>()
        val minAngles=FloatArray(labels.size){Float.MAX_VALUE}
        val maxAngles=FloatArray(labels.size){-Float.MAX_VALUE}
        val row=FloatArray(14+4*labels.size)
        val rig=Choreography.Rig { name,yaw,roll,pitch,height ->
            val idx=indexByName.getValue(name)
            val j=14+idx*4
            row[j]=yaw; row[j+1]=roll; row[j+2]=pitch; row[j+3]=height
            val value=yaw+roll+pitch+height
            minAngles[idx]=min(minAngles[idx],value)
            maxAngles[idx]=max(maxAngles[idx],value)
            seen.add(name)
        }
        for(i in 0..3) {
            DataOutputStream(File(dest,"$i.bin").outputStream().buffered()).use { out ->
                for (frame in 0..684) for (tap in 0..3) {
                    val t=frame/60f
                    val boost=tap*.247f
                    val body=Choreography.flight(i,t,boost)
                    row[0]=t;row[1]=boost
                    row[2]=body.x;row[3]=body.y;row[4]=body.z;row[5]=body.scale
                    row[6]=body.yaw;row[7]=body.roll;row[8]=body.pitch
                    row[9]=Choreography.GX;row[10]=Choreography.GY;row[11]=Choreography.GZ
                    row[12]=Choreography.aperture(t);row[13]=-t*2.84f
                    Choreography.animate(i,t,boost,tap*1.64f,rig)
                    for (number in row) {
                        assertTrue(number.isFinite())
                        out.writeFloat(number)
                    }
                }
            }
        }
        assertEquals(labels.toSet(),seen)
        for(i in labels.indices) assertTrue(labels[i],maxAngles[i]-minAngles[i]>.04f)
    }
}
