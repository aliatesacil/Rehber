package org.rehber.bileklik;
import org.junit.Test;
import static org.junit.Assert.*;
public final class UsbDeviceProfileTest {
  @Test public void privateProfileAndOtherDevices() {
    assertTrue(UsbDeviceProfile.accepts(0x1209,1));
    assertFalse(UsbDeviceProfile.accepts(0x303a,0x1001));
    assertFalse(UsbDeviceProfile.accepts(0x0483,0x5740));
    assertFalse(UsbDeviceProfile.accepts(0x1209,2));
    assertFalse(UsbDeviceProfile.accepts(0,1));
  }
}
