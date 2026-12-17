package studio.solstice.globe

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.*

class OrbitTest {
    @Test fun fiveDistinctPressesThenReset() {
        val key=Signature()
        for(t in 1..4) assertFalse(key.press(t*201L))
        assertFalse(key.press(805L))
        assertTrue(key.press(1020L))
        assertFalse(key.press(1260L))
        for(t in 1..4) assertFalse(key.press(6000L+t*200L))
        assertTrue(key.press(7040L))
    }
    @Test fun dissolveIsContinuousAndEachWordGetsAReadableInterval() {
        assertEquals(0f,OrbitPath.cut(2.42f,false),.00001f)
        assertEquals(1f,OrbitPath.cut(2.42f,true),.00001f)
        assertEquals(1f,OrbitPath.cut(9.1f,false),.00001f)
        assertEquals(0f,OrbitPath.cut(9.1f,true),.00001f)
        for (brand in listOf(true,false)) {
            assertEquals(1f,OrbitPath.cut(OrbitPath.LENGTH,brand),.00001f)
            var prev=OrbitPath.cut(0f,brand)
            for(i in 1..990) {
                val cut=OrbitPath.cut(i/60f,brand)
                assertTrue(cut in 0f..1f)
                assertTrue(abs(prev-cut)<.02f)
                prev=cut
            }
        }
    }
    @Test fun everyLetterStaysOutsideTheGlassAndWithinTheWindow() {
        for(brand in listOf(true,false)) {
            val count=if(brand)13 else 7
            for(k in 0 until count) {
                val station=(k.toFloat()/(count-1)-.5f)*(if(brand)1.79f else 1.28f)
                for(i in 0..990) {
                    val p=OrbitPath.at(i/60f,brand,k,station)
                    assertTrue(hypot(p.x,p.z)>1.036f)
                    val size=(if(brand).124f else .165f)*p.scale
                    assertTrue((max(abs(p.x),abs(p.z))+size)*.337f<.455f)
                    assertTrue(abs(p.y)+size<1.28f)
                }
            }
        }
    }
}
