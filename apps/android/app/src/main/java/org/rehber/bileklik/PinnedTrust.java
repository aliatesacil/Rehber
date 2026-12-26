package org.rehber.bileklik;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.security.cert.Certificate;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.Collection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.SSLSocketFactory;
import javax.net.ssl.TrustManagerFactory;

/**
 * TLS trust for a server whose certificate does not chain to a public root (a self-signed or
 * private-CA REHBER server). Built only from the platform: {@link CertificateFactory} reads the
 * PEM, a fresh {@link KeyStore} holds it, the default {@link TrustManagerFactory} turns it into the
 * only trust anchor for that connection. No custom {@code X509TrustManager}, no "trust all", and the
 * normal host name check of {@code HttpsURLConnection} still applies.
 *
 * <p>The Let's Encrypt root (ISRG Root X1) is not pinned: the app trusts it, and the system roots,
 * through {@code res/xml/network_security_config.xml}, so Let's Encrypt can roll its chain.
 */
final class PinnedTrust {
  static final int MAX_CERTS = 4;

  /** True when {@code pem} is empty or only the bundled Let's Encrypt root: nothing to pin. */
  static boolean needsPin(String pem) {
    if (pem == null || pem.trim().isEmpty()) return false;
    return !SetupBlob.normalizePem(pem).equals(SetupBlob.normalizePem(RootCerts.ISRG_ROOT_X1));
  }

  /** The certificates of a PEM text, or {@link IllegalArgumentException} with a Turkish reason. */
  static X509Certificate[] certificates(String pem) {
    if (pem == null || !pem.contains(SetupBlob.PEM_BEGIN))
      throw new IllegalArgumentException("Kök sertifika PEM biçiminde olmalı.");
    try {
      Collection<? extends Certificate> all =
          CertificateFactory.getInstance("X.509")
              .generateCertificates(new ByteArrayInputStream(pem.getBytes(StandardCharsets.US_ASCII)));
      if (all.isEmpty() || all.size() > MAX_CERTS)
        throw new IllegalArgumentException("Kök sertifikada 1 ile 4 arasında sertifika olmalı.");
      X509Certificate[] out = new X509Certificate[all.size()];
      int i = 0;
      for (Certificate c : all) out[i++] = (X509Certificate) c;
      return out;
    } catch (GeneralSecurityException | ClassCastException e) {
      throw new IllegalArgumentException("Kök sertifika okunamadı. Doğru dosyayı seç.");
    }
  }

  /** Socket factory that trusts only the given certificates. */
  static SSLSocketFactory socketFactory(String pem) throws GeneralSecurityException {
    X509Certificate[] certs = certificates(pem);
    KeyStore anchors = KeyStore.getInstance(KeyStore.getDefaultType());
    try {
      anchors.load(null, null);
    } catch (java.io.IOException e) {
      throw new GeneralSecurityException("keystore");
    }
    for (int i = 0; i < certs.length; i++) anchors.setCertificateEntry("rehber-" + i, certs[i]);
    TrustManagerFactory tmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
    tmf.init(anchors);
    SSLContext tls = SSLContext.getInstance("TLS");
    tls.init(null, tmf.getTrustManagers(), null);
    return tls.getSocketFactory();
  }

  private PinnedTrust() {}
}
