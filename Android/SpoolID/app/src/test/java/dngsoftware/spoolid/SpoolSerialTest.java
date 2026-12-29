package dngsoftware.spoolid;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class SpoolSerialTest {

    @Test
    public void padsToSixDigits() {
        assertEquals("000042", SpoolSerial.pad("42"));
        assertEquals("000226", SpoolSerial.pad("#226"));
        assertEquals("000201", SpoolSerial.pad("000000201"));
        assertEquals("", SpoolSerial.pad(""));
        assertEquals("", SpoolSerial.pad(null));
    }

    @Test
    public void blankAndZeroAreNotSpoolIds() {
        assertFalse(SpoolSerial.isValid(null));
        assertFalse(SpoolSerial.isValid(SpoolSerial.pad("")));
        assertFalse(SpoolSerial.isValid(SpoolSerial.pad("0")));
        assertTrue(SpoolSerial.isValid(SpoolSerial.pad("1")));
        assertTrue(SpoolSerial.isValid(SpoolSerial.pad("999999")));
    }
}
