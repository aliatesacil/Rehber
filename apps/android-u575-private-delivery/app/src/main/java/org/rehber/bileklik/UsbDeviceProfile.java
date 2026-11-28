package org.rehber.bileklik;
/** pid.codes 1209:0001 is nonunique, private in-house testing ONLY.
 * No sale, redistribution or manufactured release. RBR2 handshake still required.
 * https://pid.codes/1209/0001/
 */
public final class UsbDeviceProfile {
  public static boolean accepts(int vendor, int product) {
    return vendor == 0x1209 && product == 0x0001;
  }
  private UsbDeviceProfile() {}
}
