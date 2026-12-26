package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import org.junit.Test;

public class SetupQrTest {
  private static final String TOKEN = "0123456789abcdef0123456789abcdef+/;=";

  // The same text services/ocr/setup_qr.py makes (tests/service/setup_qr_test.py checks this string).
  static final String SAMPLE =
      "REHBER1?u=https%3A%2F%2Frehber.ornek.org&t=0123456789abcdef0123456789abcdef%2B%2F%3B%3D&c=le";

  @Test
  public void readsAddressTokenAndRoot() {
    SetupQr q = SetupQr.parse(SAMPLE);
    assertEquals("https://rehber.ornek.org", q.baseUrl);
    assertEquals(TOKEN, q.token);
    assertTrue(q.letsEncryptRoot);
    SetupQr plain = SetupQr.parse("REHBER1?t=" + "a".repeat(40) + "&u=https://r.ornek.org:8443/&x=yeni");
    assertEquals("https://r.ornek.org:8443", plain.baseUrl);   // a trailing / is dropped
    assertFalse(plain.letsEncryptRoot);                          // unknown keys are ignored
  }

  @Test
  public void refusesOtherCodesWithoutSayingTheToken() {
    for (String bad :
        new String[] {
          null, "https://rehber.ornek.org", "WIFI:S:ev;T:WPA;P:sifre;;", "REHBER1?u=https://r.ornek.org",
          "REHBER1?u=http://r.ornek.org&t=" + "a".repeat(40), "REHBER1?u=https://r.ornek.org&t=kisa",
          "REHBER1?u=https://r.ornek.org&t=%ZZ"
        }) {
      try {
        SetupQr.parse(bad);
        fail(bad);
      } catch (IllegalArgumentException e) {
        assertFalse(e.getMessage().isEmpty());
        assertFalse(e.getMessage().contains("kisa"));
      }
    }
  }

  @Test
  public void bundledRootIsIsrgRootX1AndFitsTheBracelet() throws Exception {
    X509Certificate c =
        (X509Certificate)
            CertificateFactory.getInstance("X.509")
                .generateCertificate(
                    new ByteArrayInputStream(RootCerts.ISRG_ROOT_X1.getBytes(StandardCharsets.US_ASCII)));
    byte[] sha = MessageDigest.getInstance("SHA-256").digest(c.getEncoded());
    StringBuilder hex = new StringBuilder();
    for (byte b : sha) hex.append(String.format("%02X", b));
    assertEquals(RootCerts.ISRG_ROOT_X1_SHA256, hex.toString());
    assertTrue(c.getSubjectX500Principal().getName().contains("ISRG Root X1"));
    int bytes = RootCerts.ISRG_ROOT_X1.getBytes(StandardCharsets.UTF_8).length;
    assertTrue(bytes >= SetupBlob.MIN_CA && bytes <= SetupBlob.MAX_CA);
  }
}
