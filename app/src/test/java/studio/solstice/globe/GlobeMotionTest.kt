package studio.solstice.globe

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.*

class GlobeMotionTest {
    @Test fun oneHandTurnsOnly() {
        val m=GlobeMotion()
        m.apply((PI/2).toFloat(),1f,0f,0f,0f,0f,false)
        assertEquals(.26f,m.radius,1e-6f)
        assertEquals(sqrt(.5f),m.y,1e-6f)
        assertEquals(sqrt(.5f),m.w,1e-6f)
    }
    @Test fun pinchRotatesAndScalesInOneUpdate() {
        val m=GlobeMotion()
        m.apply(1f,1.2f,60f,0f,0f,2f,true)
        assertEquals(.312f,m.radius,1e-6f)
        assertEquals(0f,m.y,1e-6f)
        assertEquals(.5f,m.z,1e-6f)
        assertEquals(sqrt(.75f),m.w,1e-6f)
    }
    @Test fun skyContactMovesWithTheGlobe() {
        val m=GlobeMotion()
        val y=500f-1000f*m.centerY/GlobeMotion.VOLUME
        assertEquals(.70f,m.skyHeight(500f,y-200f,500f,1000),.001f)
        m.apply(0f,1f,90f,0f,0f,1f,true)
        assertEquals(0f,m.skyHeight(500f,300f,500f,1000),.001f)
        assertEquals(.70f,m.skyHeight(300f,500f,500f,1000),.001f)
    }
    @Test fun supportTracksTheBottomWhenResized() {
        val m=GlobeMotion()
        for(factor in listOf(1f,3f,.1f,2f)) {
            m.apply(0f,factor,28f,0f,1f,0f,true)
            assertEquals(-GlobeMotion.VOLUME*.5f+GlobeMotion.FLOOR_EPSILON,
                m.centerY-1.011f*m.radius,.00005f)
        }
        repeat(360) {
            m.apply(0f,1f,1f,0f,0f,1f,true)
            val up=1-2*(m.x*m.x+m.z*m.z)
            val width=sqrt(max(0f,1f-up*up))
            val foot=m.centerY-(.986f*up+.869f*width+.021f)*m.radius
            assertTrue(foot>=-.455f)
            assertTrue(m.centerY-m.radius>=-.455f)
        }
    }
    @Test fun upperBoundAndLowerBound() {
        val m=GlobeMotion()
        m.apply(0f,9f,0f,0f,0f,0f,true)
        assertEquals(.337f,m.radius,1e-6f)
        m.apply(0f,.1f,0f,0f,0f,0f,true)
        assertEquals(.135f,m.radius,1e-6f)
    }
    @Test fun rotationStaysNormalized() {
        val m=GlobeMotion()
        repeat(20000){ m.apply(.02f,1f,1.72f,.2f,.6f,.52f,it%2==1) }
        m.apply(0f,Float.NaN,Float.NaN,0f,0f,0f,true)
        assertEquals(1f,m.x*m.x+m.y*m.y+m.z*m.z+m.w*m.w,1e-5f)
        assertEquals(.26f,m.radius,1e-6f)
    }
}
