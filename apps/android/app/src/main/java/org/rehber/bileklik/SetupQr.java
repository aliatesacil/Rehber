package org.rehber.bileklik;

import java.io.UnsupportedEncodingException;
import java.net.URLDecoder;
import java.util.Arrays;

/**
 * The server's setup QR code (services/ocr/setup_qr.py): the address and the device token, so a
 * helper does not have to type a 32+ character secret on the phone.
 *
 * <p>Text: {@code REHBER1?u=<address>&t=<token>[&c=le]}, values percent-encoded (UTF-8). {@code
 * c=le}: the server's certificate comes from Let's Encrypt, so the root certificate is ISRG Root X1
 * ({@link RootCerts}). Unknown keys are ignored, so a later server may add some. The token is never
 * put into an error message.
 */
final class SetupQr {
  static final String PREFIX = "REHBER1?";

  final String baseUrl;
  final String token;
  final boolean letsEncryptRoot;

  private SetupQr(String baseUrl, String token, boolean letsEncryptRoot) {
    this.baseUrl = baseUrl;
    this.token = token;
    this.letsEncryptRoot = letsEncryptRoot;
  }

  /** A setup code, or {@link IllegalArgumentException} with a speakable Turkish reason. */
  static SetupQr parse(String raw) {
    if (raw == null || !raw.startsWith(PREFIX))
      throw new IllegalArgumentException(
          "Bu karekod REHBER sunucusunun kurulum karekodu değil. Sunucuda setup_qr.py'nin gösterdiği karekodu tara.");
    String url = null, token = null;
    boolean le = false;
    for (String part : raw.substring(PREFIX.length()).split("&")) {
      int eq = part.indexOf('=');
      if (eq <= 0) continue;
      String key = part.substring(0, eq), value = decode(part.substring(eq + 1));
      if (key.equals("u")) url = value;
      else if (key.equals("t")) token = value;
      else if (key.equals("c")) le = value.equals("le");
    }
    if (url == null || token == null)
      throw new IllegalArgumentException("Karekodda sunucu adresi ya da belirteç eksik.");
    while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
    // the bracelet's own rules (SetupBlob); their messages never contain the value
    SetupBlob.baseUrl(url);
    byte[] t = SetupBlob.token(token);
    Arrays.fill(t, (byte) 0);
    return new SetupQr(url, token, le);
  }

  private static String decode(String v) {
    try {
      return URLDecoder.decode(v, "UTF-8");
    } catch (UnsupportedEncodingException | IllegalArgumentException e) {
      throw new IllegalArgumentException("Karekod bozuk okundu. Yeniden tara.");
    }
  }
}
