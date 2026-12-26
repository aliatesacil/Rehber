package org.rehber.bileklik;

import java.io.ByteArrayInputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.Arrays;
import java.util.Base64;
import java.util.Collection;
import java.util.zip.CRC32;

/** RCF1 commissioning record. No logging, preferences, export or secret readback. */
public final class CellularSettingsBinary {
  public static final int MAX_BYTES = 4366;
  /** V11 bracelets (nRF9151 modem, RC_CA_MAX) store at most 3584 PEM bytes; V10 accepts 4096. */
  public static final int MAX_PEM = 3584;
  public static String certificate(byte[] input) {
    if (input == null || input.length > 8192) throw new IllegalArgumentException("CA dosyası en fazla 8 KB olmalı.");
    try {
      Collection<? extends java.security.cert.Certificate> all = CertificateFactory.getInstance("X.509")
        .generateCertificates(new ByteArrayInputStream(input));
      if (all.size() != 1) throw new IllegalArgumentException();
      X509Certificate cert = (X509Certificate) all.iterator().next();
      cert.checkValidity();
      boolean[] usage = cert.getKeyUsage();
      if (cert.getBasicConstraints() < 0 || (usage != null && (usage.length <= 5 || !usage[5]))) throw new IllegalArgumentException();
      String body = Base64.getMimeEncoder(64, new byte[] {'\n'}).encodeToString(cert.getEncoded());
      String pem = "-----BEGIN CERTIFICATE-----\n" + body + "\n-----END CERTIFICATE-----\n";
      if (pem.length() > MAX_PEM) throw new IllegalArgumentException();
      return pem;
    } catch (Exception e) { throw new IllegalArgumentException("Tek, geçerli tarihli bir CA sertifikası seç. Hizmetin sağlayıcısından alınmalı."); }
  }
  static boolean apnOk(String apn) {
    return apn != null && apn.matches("[A-Za-z0-9-][A-Za-z0-9.-]{0,62}") && !apn.endsWith(".");
  }
  static boolean hostOk(String host) {
    return host != null && host.length() >= 3 && host.length() <= 63 && host.contains(".") && host.matches(".*[A-Za-z].*") &&
        host.matches("[A-Za-z0-9]+(?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\\.[A-Za-z0-9]+(?:[A-Za-z0-9-]*[A-Za-z0-9])?)+");
  }
  static boolean tokenOk(String token) {
    return token != null && token.matches("[A-Za-z0-9._~+/=-]{32,128}");
  }
  public static byte[] encode(String apn, String host, String token, String pem) {
    if (!apnOk(apn))
      throw new IllegalArgumentException("Operatörün APN adını gir: en fazla 63 harf, rakam, nokta veya tire.");
    if (!hostOk(host))
      throw new IllegalArgumentException("Hizmet alan adını gir; https://, bağlantı yolu veya port ekleme.");
    if (!tokenOk(token))
      throw new IllegalArgumentException("Hizmetin verdiği 32–128 karakterlik erişim anahtarını gir.");
    if (pem == null || pem.length() < 128 || pem.length() > MAX_PEM ||
        !pem.matches("-----BEGIN CERTIFICATE-----\n(?:[A-Za-z0-9+/=]{1,64}\n)+-----END CERTIFICATE-----\n"))
      throw new IllegalArgumentException("CA sertifikasını seç.");
    byte[] a = apn.getBytes(StandardCharsets.US_ASCII), h = host.getBytes(StandardCharsets.US_ASCII),
      t = token.getBytes(StandardCharsets.US_ASCII), c = pem.getBytes(StandardCharsets.US_ASCII);
    try {
      ByteBuffer b = ByteBuffer.allocate(16 + a.length + h.length + t.length + c.length).order(ByteOrder.LITTLE_ENDIAN);
      b.put(new byte[] {'R','C','F','1'}).put((byte)a.length).put((byte)h.length).putShort((short)t.length).putShort((short)c.length).putShort((short)0);
      b.put(a).put(h).put(t).put(c); finish(b.array()); return b.array();
    } finally { Arrays.fill(t,(byte)0); }
  }
  public static byte[] clear() {
    byte[] b = new byte[16]; b[0]='R';b[1]='C';b[2]='F';b[3]='1';b[10]=1;finish(b);return b;
  }
  private static void finish(byte[] b) { CRC32 crc=new CRC32();crc.update(b,0,b.length-4);ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).putInt(b.length-4,(int)crc.getValue()); }
  public static long checksum(byte[] b) {
    if (b==null || b.length<16 || b.length>MAX_BYTES || b[0]!='R'||b[1]!='C'||b[2]!='F'||b[3]!='1') throw new IllegalArgumentException("Ayar paketi geçersiz.");
    CRC32 crc=new CRC32();crc.update(b,0,b.length-4);
    long received=Integer.toUnsignedLong(ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).getInt(b.length-4));
    if (crc.getValue()!=received) throw new IllegalArgumentException("Ayar paketi bütünlüğü bozuk.");return received;
  }
  private CellularSettingsBinary() {}
}
