package org.rehber.bileklik;

import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

/**
 * Turns a decoded QR payload into one short Turkish sentence. Nothing is ever opened: links are
 * read as their domain only (with a warning for plain http or raw IP addresses), Wi-Fi codes as
 * the network name (never the password), and Turkish "TR Karekod" payment codes as merchant and
 * amount (CRC-checked: a changed payment code is called out). GS1 codes (the İTS DataMatrix on
 * every medicine box) and EAN/UPC barcodes go through {@link Gs1Code}: expiry date from the code,
 * never guessed. {@link #redact} gives the payload with secrets removed for every other use (screen,
 * TalkBack, recent list, summary); the raw payload must not leave the scanner. Pure Java,
 * unit-tested.
 */
public final class QrContent {
  private static final Locale TR = Locale.forLanguageTag("tr-TR");
  static final int MAX_TEXT_CHARS = 300;

  public enum Kind {
    URL,
    WIFI,
    PHONE,
    SMS,
    EMAIL,
    GEO,
    CONTACT,
    PAYMENT,
    PRODUCT,
    OTP,
    TEXT,
    EMPTY
  }

  public static final class Description {
    public final Kind kind;
    public final String speech;

    Description(Kind kind, String speech) {
      this.kind = kind;
      this.speech = speech;
    }
  }

  /** Wi-Fi fields that carry a secret: only {@code P} (the password; {@code PH2} is not one). */
  private static final Set<String> WIFI_SECRET_KEYS = new HashSet<>(Arrays.asList("p"));

  /** Query parameters whose value is a credential (compared lower-case). */
  private static final Set<String> SECRET_PARAMS =
      new HashSet<>(
          Arrays.asList(
              "password", "passwd", "pass", "pwd", "sifre", "şifre", "parola", "secret", "token",
              "access_token", "id_token", "refresh_token", "auth_token", "api_key", "apikey"));

  /**
   * The payload with every secret-bearing field removed: the Wi-Fi password ({@code P:}),
   * a password in a link's user-info, credential query parameters ({@code token=},
   * {@code password=} …) and two-factor seeds ({@code otpauth://…?secret=},
   * {@code otpauth-migration://…?data=}). This, never the raw payload, is what may be shown,
   * read by TalkBack, stored for "repeat", summarised or spoken. Backslash escapes inside
   * Wi-Fi fields are honoured, so an escaped {@code \;} never leaks the rest of a password.
   */
  public static String redact(String raw) {
    String s = raw == null ? "" : raw.trim().replace(Gs1Code.GS, ' ');
    if (s.startsWith(Gs1Code.EAN13_PREFIX) || s.startsWith(Gs1Code.EAN8_PREFIX)) s = s.substring(3);
    String lower = s.toLowerCase(Locale.ROOT);
    if (lower.startsWith("wifi:")) return redactWifi(s);
    if (lower.startsWith("http://")
        || lower.startsWith("https://")
        || lower.startsWith("www.")
        || lower.startsWith("otpauth://")
        || lower.startsWith("otpauth-migration://")) {
      return redactLink(s, lower.startsWith("otpauth-migration://"));
    }
    return s;
  }

  private static String redactWifi(String s) {
    int head = s.indexOf(':') + 1;
    StringBuilder out = new StringBuilder(s.length()).append(s, 0, head);
    int i = head;
    while (i < s.length()) {
      int end = i;
      int keyEnd = -1;
      while (end < s.length() && s.charAt(end) != ';') {
        char c = s.charAt(end);
        if (c == '\\' && end + 1 < s.length()) {
          end += 2;
          continue;
        }
        if (c == ':' && keyEnd < 0) keyEnd = end;
        end++;
      }
      int next = Math.min(s.length(), end + 1); // the ';' belongs to this field
      boolean secret =
          keyEnd >= 0 && WIFI_SECRET_KEYS.contains(s.substring(i, keyEnd).trim().toLowerCase(Locale.ROOT));
      if (!secret) out.append(s, i, next);
      i = next;
    }
    return out.toString();
  }

  /** {@code migration}: an authenticator export, whose {@code data=} holds every seed. */
  private static String redactLink(String s, boolean migration) {
    int scheme = s.indexOf("://");
    int authStart = scheme >= 0 ? scheme + 3 : 0;
    int authEnd = s.length();
    for (char c : new char[] {'/', '?', '#'}) {
      int i = s.indexOf(c, authStart);
      if (i >= 0 && i < authEnd) authEnd = i;
    }
    StringBuilder out = new StringBuilder(s.length());
    out.append(s, 0, authStart);
    String authority = s.substring(authStart, authEnd);
    int at = authority.lastIndexOf('@');
    if (at >= 0) {
      String user = authority.substring(0, at);
      int colon = user.indexOf(':');
      if (colon >= 0) user = user.substring(0, colon);
      authority = user + authority.substring(at);
    }
    out.append(authority);
    String rest = s.substring(authEnd);
    int hash = rest.indexOf('#');
    String fragment = hash >= 0 ? rest.substring(hash) : "";
    if (hash >= 0) rest = rest.substring(0, hash);
    int q = rest.indexOf('?');
    if (q < 0) return out.append(rest).append(fragment).toString();
    out.append(rest, 0, q);
    StringBuilder kept = new StringBuilder();
    for (String param : rest.substring(q + 1).split("&")) {
      if (param.isEmpty()) continue;
      int eq = param.indexOf('=');
      String name = decode(eq >= 0 ? param.substring(0, eq) : param).trim().toLowerCase(Locale.ROOT);
      if (SECRET_PARAMS.contains(name) || (migration && name.equals("data"))) continue;
      if (kept.length() > 0) kept.append('&');
      kept.append(param);
    }
    if (kept.length() > 0) out.append('?').append(kept);
    return out.append(fragment).toString();
  }

  private static String decode(String s) {
    try {
      return URLDecoder.decode(s, StandardCharsets.UTF_8.name());
    } catch (IllegalArgumentException | java.io.UnsupportedEncodingException e) {
      return s;
    }
  }

  /** Value of {@code name} in a link's query string (URL-decoded), or null. */
  static String queryParam(String s, String name) {
    int q = s.indexOf('?');
    if (q < 0) return null;
    int hash = s.indexOf('#', q);
    String query = hash >= 0 ? s.substring(q + 1, hash) : s.substring(q + 1);
    for (String param : query.split("&")) {
      int eq = param.indexOf('=');
      if (eq > 0 && decode(param.substring(0, eq)).equalsIgnoreCase(name)) {
        return decode(param.substring(eq + 1));
      }
    }
    return null;
  }

  public static Description describe(String raw) {
    return describe(raw, LocalDate.now());
  }

  /**
   * As {@link #describe(String)}, with the date expiry warnings are measured against. A raw value
   * prefixed with {@link Gs1Code#EAN13_PREFIX} / {@link Gs1Code#EAN8_PREFIX} is a 1-D product
   * barcode (the scanner adds the prefix from the barcode format).
   */
  public static Description describe(String raw, LocalDate today) {
    String s = raw == null ? "" : raw.trim();
    if (s.isEmpty()) return new Description(Kind.EMPTY, "Karekod boş.");
    // Not s: String.trim() also drops a leading FNC1 (GS, U+001D) that marks GS1 data.
    if (!s.startsWith("000201")) {
      String product = Gs1Code.describe(raw, today);
      if (product != null) return new Description(Kind.PRODUCT, product);
    }
    String lower = s.toLowerCase(Locale.ROOT);
    if (lower.startsWith("wifi:")) return wifi(s);
    if (lower.startsWith("otpauth://") || lower.startsWith("otpauth-migration://")) return otp(s);
    if (lower.startsWith("http://") || lower.startsWith("https://") || lower.startsWith("www.")) {
      return url(s);
    }
    if (lower.startsWith("tel:")) {
      return new Description(Kind.PHONE, "Telefon numarası karekodu: " + spacedDigits(s.substring(4)) + ". Arama yapılmadı.");
    }
    if (lower.startsWith("smsto:") || lower.startsWith("sms:")) {
      String body = s.substring(s.indexOf(':') + 1);
      String number = body.contains(":") ? body.substring(0, body.indexOf(':')) : body;
      return new Description(Kind.SMS, "SMS karekodu, numara: " + spacedDigits(number) + ". Mesaj gönderilmedi.");
    }
    if (lower.startsWith("mailto:")) {
      String addr = s.substring(7);
      int q = addr.indexOf('?');
      if (q >= 0) addr = addr.substring(0, q);
      return new Description(Kind.EMAIL, "E-posta adresi karekodu: " + addr + ".");
    }
    if (lower.startsWith("geo:")) return new Description(Kind.GEO, "Konum karekodu. Harita açılmadı.");
    if (lower.startsWith("begin:vcard") || lower.startsWith("mecard:")) return contact(s);
    if (s.startsWith("000201")) {
      Description pay = payment(s);
      if (pay != null) return pay;
    }
    if (s.startsWith(LabelBook.STICKER)) return new Description(Kind.TEXT, LabelBook.BLANK);
    String safe = redact(s);
    String text = safe.length() > MAX_TEXT_CHARS ? safe.substring(0, MAX_TEXT_CHARS) + "…" : safe;
    return new Description(Kind.TEXT, "Karekod metni: " + text);
  }

  /** Two-factor setup or authenticator export: name the service, never the secret. */
  private static Description otp(String s) {
    if (s.toLowerCase(Locale.ROOT).startsWith("otpauth-migration://")) {
      return new Description(
          Kind.OTP,
          "Doğrulama uygulaması aktarım karekodu. Gizli anahtarlar okunmaz ve gösterilmez.");
    }
    String issuer = queryParam(s, "issuer");
    if (issuer == null || issuer.trim().isEmpty()) {
      int slash = s.indexOf('/', s.indexOf("://") + 3);
      int end = s.indexOf('?');
      String label = slash >= 0 ? decode(s.substring(slash + 1, end > slash ? end : s.length())) : "";
      int colon = label.indexOf(':');
      issuer = colon > 0 ? label.substring(0, colon) : "";
    }
    issuer = issuer.trim();
    return new Description(
        Kind.OTP,
        "İki adımlı doğrulama karekodu"
            + (issuer.isEmpty() ? "" : ", hizmet: " + issuer)
            + ". Gizli anahtar okunmaz ve gösterilmez.");
  }

  private static Description url(String s) {
    String rest = s;
    boolean https = s.toLowerCase(Locale.ROOT).startsWith("https://");
    int scheme = rest.indexOf("://");
    if (scheme >= 0) rest = rest.substring(scheme + 3);
    int end = rest.length();
    for (char c : new char[] {'/', '?', '#'}) {
      int i = rest.indexOf(c);
      if (i >= 0 && i < end) end = i;
    }
    String host = rest.substring(0, end);
    int at = host.lastIndexOf('@');
    boolean userInfo = at >= 0;
    if (userInfo) host = host.substring(at + 1);
    int colon = host.lastIndexOf(':');
    if (colon > 0 && !host.endsWith("]")) host = host.substring(0, colon);
    host = host.toLowerCase(Locale.ROOT);
    if (host.startsWith("www.")) host = host.substring(4);
    if (host.isEmpty()) return new Description(Kind.TEXT, "Karekod metni: " + s);
    StringBuilder sb = new StringBuilder("Bağlantı karekodu. Alan adı: ").append(host).append('.');
    if (host.matches("[0-9.]+") || host.startsWith("[")) sb.append(" Dikkat: alan adı yerine IP adresi var.");
    if (userInfo) sb.append(" Dikkat: bağlantı yanıltıcı olabilir.");
    if (!https && s.toLowerCase(Locale.ROOT).startsWith("http://")) sb.append(" Güvenli olmayan bağlantı.");
    sb.append(" Bağlantı otomatik açılmadı.");
    return new Description(Kind.URL, sb.toString());
  }

  private static Description wifi(String s) {
    String ssid = field(s, "S");
    String type = field(s, "T");
    String pass = field(s, "P");
    StringBuilder sb = new StringBuilder("Wi-Fi karekodu. Ağ adı: ");
    sb.append(ssid == null || ssid.isEmpty() ? "belirtilmemiş" : ssid).append('.');
    boolean open = (type == null || type.equalsIgnoreCase("nopass") || type.isEmpty())
        && (pass == null || pass.isEmpty());
    sb.append(open ? " Şifresiz ağ." : " Şifreli ağ; şifre güvenlik için okunmaz ve gösterilmez.");
    return new Description(Kind.WIFI, sb.toString());
  }

  /** Value of {@code KEY:value;} in WIFI:/MECARD: payloads, honouring backslash escapes. */
  static String field(String s, String key) {
    int start = s.indexOf(':') + 1;
    while (start > 0 && start < s.length()) {
      int end = start;
      StringBuilder value = new StringBuilder();
      String k = null;
      while (end < s.length()) {
        char c = s.charAt(end);
        if (c == '\\' && end + 1 < s.length()) {
          value.append(s.charAt(end + 1));
          end += 2;
          continue;
        }
        if (c == ':' && k == null) {
          k = value.toString();
          value.setLength(0);
        } else if (c == ';') {
          break;
        } else {
          value.append(c);
        }
        end++;
      }
      if (k != null && k.equalsIgnoreCase(key)) return value.toString();
      start = end + 1;
    }
    return null;
  }

  private static Description contact(String s) {
    String name = null;
    if (s.toLowerCase(Locale.ROOT).startsWith("mecard:")) {
      name = field(s, "N");
      if (name != null) name = name.replace(",", " ").trim();
    } else {
      for (String line : s.split("\\r?\\n")) {
        String l = line.trim();
        if (l.toUpperCase(Locale.ROOT).startsWith("FN")) {
          int c = l.indexOf(':');
          if (c >= 0) name = l.substring(c + 1).trim();
          break;
        }
      }
    }
    return new Description(
        Kind.CONTACT,
        name == null || name.isEmpty() ? "Kartvizit karekodu." : "Kartvizit karekodu: " + name + ".");
  }

  /**
   * EMVCo merchant-presented QR (TR Karekod): tag 59 merchant, 60 city, 54 amount, 53 currency
   * 949=TRY, 63 CRC-16. A well-formed code whose CRC does not match is reported as possibly changed;
   * a malformed one is plain text.
   */
  private static Description payment(String s) {
    Gs1Code.Payment p = Gs1Code.parseEmv(s);
    if (p == null || !p.valid) return null;
    return new Description(Kind.PAYMENT, Gs1Code.describeEmv(p));
  }

  private static String spacedDigits(String number) {
    String n = number.trim();
    String normal = EmergencyPlan.normalize(n);
    if (normal != null) return EmergencyPlan.spoken(normal);
    return n.toUpperCase(TR);
  }

  private QrContent() {}
}
