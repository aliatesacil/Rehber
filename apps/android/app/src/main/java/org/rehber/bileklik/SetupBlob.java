package org.rehber.bileklik;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.zip.CRC32;

/**
 * BLE first-setup record ({@code RST1}) and its write frames, as fixed by
 * {@code docs/architecture/TELEFONSUZ_AJAN.md} §3. Pure Java: no Android, no logging.
 *
 * <p>Blob: ASCII {@code RST1}, then TLVs {@code type u8, length u16 LE, value}. Frames written to
 * the SETUP characteristic: BEGIN {@code 01, len u16 LE, crc32 u32 LE}, DATA {@code 02, offset u16
 * LE, 1..240 bytes}, COMMIT {@code 03}, ABORT {@code 04}. The bracelet answers COMMIT (or a broken
 * transfer) with event 16 {@code SETUP_RESULT}; see {@link #resultMessage(int)}.
 *
 * <p>Every field is optional: a field left out keeps the value stored on the bracelet. A non-empty
 * Wi-Fi list or contact list replaces the stored list as a whole.
 */
public final class SetupBlob {
  public static final byte[] MAGIC = {'R', 'S', 'T', '1'};
  public static final int MIN_BYTES = 8, MAX_BYTES = 3072;

  public static final int FRAME_BEGIN = 0x01, FRAME_DATA = 0x02, FRAME_COMMIT = 0x03,
      FRAME_ABORT = 0x04;
  /** DATA header: frame type + u16 offset. */
  public static final int DATA_HEADER = 3;
  /** ATT write request header (opcode + handle) inside the negotiated MTU. */
  public static final int ATT_WRITE_HEADER = 3;
  public static final int DEFAULT_MTU = 23, REQUESTED_MTU = 247;
  /** DATA payload at the default ATT MTU 23: 20-byte write minus the 3-byte DATA header. */
  public static final int DEFAULT_DATA_PAYLOAD = DEFAULT_MTU - ATT_WRITE_HEADER - DATA_HEADER;
  public static final int MAX_DATA_PAYLOAD = 240;

  public static final int T_WIFI_SSID = 0x01, T_WIFI_PASSWORD = 0x02, T_BASE_URL = 0x10,
      T_TOKEN = 0x11, T_ROOT_CA = 0x12, T_PROFILE = 0x20, T_FALL = 0x21, T_CLOUD = 0x22,
      T_WRIST = 0x23, T_SPEECH_RATE = 0x24, T_USER_NAME = 0x25, T_QUIET = 0x26,
      T_CONTACT = 0x30, T_CONTACTS_CLEAR = 0x31, T_FACTORY_RESET = 0x7F;

  public static final int MAX_WIFI = 3, MAX_CONTACTS = 3;
  public static final int PROFILE_CHILD = 0, PROFILE_STANDARD = 1, PROFILE_SENIOR = 2,
      PROFILE_EXPERT = 3;
  public static final int FALL_BY_PROFILE = 0, FALL_ON = 1, FALL_OFF = 2;
  public static final int WRIST_LEFT = 0, WRIST_RIGHT = 1;
  public static final int MIN_RATE = 100, MAX_RATE = 300;
  public static final int MAX_URL = 120, MIN_TOKEN = 32, MAX_TOKEN = 128, MIN_CA = 128,
      MAX_CA = 2800, MAX_SSID = 32, MIN_PASSWORD = 8, MAX_PASSWORD = 64, MAX_NAME = 32;
  public static final String PEM_BEGIN = "-----BEGIN CERTIFICATE-----";
  public static final String PEM_END = "-----END CERTIFICATE-----";

  /** {@code SETUP_RESULT} codes (event 16, result byte 6). */
  public static final int RESULT_SAVED = 0, RESULT_WINDOW_CLOSED = 1, RESULT_FRAME = 2,
      RESULT_CRC = 3, RESULT_INVALID = 4, RESULT_TOO_LARGE = 5, RESULT_STORAGE = 6;

  /**
   * The bracelet's link check, a while after {@link #RESULT_SAVED}: one more {@code SETUP_RESULT}, 16 +
   * the result in firmware/poc/LinkCheck.h (docs/architecture/TELEFONSUZ_AJAN.md section 3.4).
   */
  public static final int RESULT_LINK_OK = 16, RESULT_LINK_MISSING = 17, RESULT_LINK_NO_NETWORK = 18,
      RESULT_LINK_BAD_PASSWORD = 19, RESULT_LINK_WIFI_FAILED = 20, RESULT_LINK_NO_ADDRESS = 21,
      RESULT_LINK_UNREACHABLE = 22, RESULT_LINK_CERTIFICATE = 23, RESULT_LINK_TOKEN = 24,
      RESULT_LINK_SERVER_ERROR = 25;

  /** True for a link-check result (16..25), which follows a saved setup. */
  public static boolean isLinkResult(int code) {
    return code >= RESULT_LINK_OK && code <= RESULT_LINK_SERVER_ERROR;
  }

  /** Which input a validation error belongs to, so the screen can move focus there. */
  public enum Field {
    WIFI_SSID, WIFI_PASSWORD, WIFI_COUNT, BASE_URL, TOKEN, ROOT_CA, PROFILE, FALL, CLOUD, WRIST,
    SPEECH_RATE, USER_NAME, QUIET, CONTACT, CONTACT_COUNT, SIZE, EMPTY
  }

  /** Validation failure with a Turkish, speakable message. Never contains the secret value. */
  public static final class Invalid extends IllegalArgumentException {
    public final Field field;
    /** Zero-based Wi-Fi network or contact index, -1 when not applicable. */
    public final int index;

    Invalid(Field field, int index, String message) {
      super(message);
      this.field = field;
      this.index = index;
    }
  }

  public static final class WifiNetwork {
    public final String ssid, password;

    /** {@code password} may be empty (open network) but not null. */
    public WifiNetwork(String ssid, String password) {
      this.ssid = ssid;
      this.password = password == null ? "" : password;
    }
  }

  /** Values to send; {@code null} (or an empty Wi-Fi list) means "keep what the bracelet has". */
  public static final class Settings {
    public boolean factoryReset;
    public final List<WifiNetwork> wifi = new ArrayList<>();
    public String baseUrl, token, rootCaPem;
    public Integer profile, fallMode, cloudConsent, wrist, speechRateWpm, quiet;
    /** Empty string clears the stored name. */
    public String userName;
    /** E.164 numbers. Empty list sends "clear contacts" (0x31); null keeps the stored list. */
    public List<String> contacts;
  }

  /** Builds and validates the {@code RST1} blob. Throws {@link Invalid} with a Turkish message. */
  public static byte[] build(Settings s) {
    if (s == null) throw new Invalid(Field.EMPTY, -1, "Gönderilecek ayar yok.");
    Buffer out = new Buffer();
    try {
      return build(s, out);
    } finally {
      out.wipe();
    }
  }

  /** Lets the scratch buffer, which holds passwords and the token, be zeroed after use. */
  private static final class Buffer extends ByteArrayOutputStream {
    Buffer() {
      super(512);
    }

    void wipe() {
      Arrays.fill(buf, (byte) 0);
      count = 0;
    }
  }

  private static byte[] build(Settings s, Buffer out) {
    out.write(MAGIC, 0, MAGIC.length);
    // 0x7F first: the bracelet erases everything, then applies the rest of this blob.
    if (s.factoryReset) tlv(out, T_FACTORY_RESET, new byte[0]);

    if (s.wifi.size() > MAX_WIFI)
      throw new Invalid(Field.WIFI_COUNT, -1, "En çok " + MAX_WIFI + " Wi-Fi ağı gönderilebilir.");
    for (int i = 0; i < s.wifi.size(); i++) {
      WifiNetwork n = s.wifi.get(i);
      String which = (i + 1) + ". Wi-Fi ağının";
      byte[] ssid = utf8(n == null ? null : n.ssid);
      if (ssid == null || ssid.length < 1 || ssid.length > MAX_SSID)
        throw new Invalid(Field.WIFI_SSID, i, which + " adı 1 ile 32 bayt arasında olmalı.");
      // Control characters: not in §3.2, but the bracelet refuses them (result 4).
      if (hasControl(n.ssid))
        throw new Invalid(Field.WIFI_SSID, i, which + " adında satır sonu veya kontrol karakteri olmamalı.");
      if (hasControl(n.password))
        throw new Invalid(
            Field.WIFI_PASSWORD, i, which + " parolasında satır sonu veya kontrol karakteri olmamalı.");
      byte[] password = utf8(n.password);
      if (password.length != 0 && (password.length < MIN_PASSWORD || password.length > MAX_PASSWORD))
        throw new Invalid(
            Field.WIFI_PASSWORD, i,
            which + " parolası 8 ile 64 karakter arasında olmalı. Açık ağ için boş bırak.");
      // 0x02 must follow its 0x01 directly.
      tlv(out, T_WIFI_SSID, ssid);
      tlv(out, T_WIFI_PASSWORD, password);
      Arrays.fill(password, (byte) 0);
    }

    if (s.baseUrl != null) tlv(out, T_BASE_URL, baseUrl(s.baseUrl));
    if (s.token != null) {
      byte[] token = token(s.token);
      tlv(out, T_TOKEN, token);
      Arrays.fill(token, (byte) 0);
    }
    if (s.rootCaPem != null) tlv(out, T_ROOT_CA, rootCa(s.rootCaPem));

    if (s.profile != null)
      tlv(out, T_PROFILE, u8(s.profile, 0, 3, Field.PROFILE, "Profil geçersiz."));
    if (s.fallMode != null)
      tlv(out, T_FALL, u8(s.fallMode, 0, 2, Field.FALL, "Düşme algılama seçimi geçersiz."));
    if (s.cloudConsent != null)
      tlv(out, T_CLOUD, u8(s.cloudConsent, 0, 1, Field.CLOUD, "Yapay zekâ izni seçimi geçersiz."));
    if (s.wrist != null)
      tlv(out, T_WRIST, u8(s.wrist, 0, 1, Field.WRIST, "Bilek seçimi geçersiz."));
    if (s.speechRateWpm != null) {
      int rate = s.speechRateWpm;
      if (rate < MIN_RATE || rate > MAX_RATE)
        throw new Invalid(
            Field.SPEECH_RATE, -1, "Konuşma hızı dakikada 100 ile 300 kelime arasında olmalı.");
      tlv(out, T_SPEECH_RATE, new byte[] {(byte) rate, (byte) (rate >>> 8)});
    }
    if (s.userName != null) tlv(out, T_USER_NAME, userName(s.userName));
    if (s.quiet != null) tlv(out, T_QUIET, u8(s.quiet, 0, 1, Field.QUIET, "Sessiz kip seçimi geçersiz."));

    if (s.contacts != null) {
      if (s.contacts.size() > MAX_CONTACTS)
        throw new Invalid(Field.CONTACT_COUNT, -1, "En çok " + MAX_CONTACTS + " acil kişi gönderilebilir.");
      if (s.contacts.isEmpty()) tlv(out, T_CONTACTS_CLEAR, new byte[0]);
      for (int i = 0; i < s.contacts.size(); i++) {
        String c = s.contacts.get(i);
        if (!isE164(c))
          throw new Invalid(
              Field.CONTACT, i,
              (i + 1) + ". acil kişinin numarası geçersiz. Ülke koduyla yaz, örneğin +905321234567.");
        tlv(out, T_CONTACT, c.getBytes(StandardCharsets.US_ASCII));
      }
    }

    // A bare factory reset is 7 bytes, below BEGIN's minimum of 8. Clearing the contacts as well
    // changes nothing (the reset already erased them) and makes the blob valid.
    if (out.size() < MIN_BYTES && s.factoryReset && s.contacts == null)
      tlv(out, T_CONTACTS_CLEAR, new byte[0]);
    byte[] blob = out.toByteArray();
    if (blob.length < MIN_BYTES) {
      int size = blob.length;
      Arrays.fill(blob, (byte) 0);
      throw new Invalid(
          Field.EMPTY, -1,
          size <= MAGIC.length
              ? "Gönderilecek ayar yok. En az bir ayar seç."
              : "Bu işlem tek başına gönderilemez. Bir ayar daha seç.");
    }
    if (blob.length > MAX_BYTES) {
      int size = blob.length;
      Arrays.fill(blob, (byte) 0);
      throw new Invalid(
          Field.SIZE, -1,
          "Ayarlar çok büyük: " + size + " bayt, en çok " + MAX_BYTES
              + ". Daha kısa bir kök sertifika seç ya da ağ sayısını azalt.");
    }
    return blob;
  }

  /** {@code +} then 7–15 digits, first digit 1–9. */
  public static boolean isE164(String s) {
    return s != null && s.matches("\\+[1-9][0-9]{6,14}");
  }

  /** CRLF/CR to LF, surrounding blanks removed, single trailing newline. Null stays null. */
  public static String normalizePem(String pem) {
    if (pem == null) return null;
    String t = pem.replace("\r\n", "\n").replace('\r', '\n').trim();
    return t.isEmpty() ? "" : t + "\n";
  }

  static byte[] baseUrl(String url) {   // package: SetupQr checks a scanned address the same way
    byte[] b = utf8(url);
    String rule = "Sunucu adresi https:// ile başlamalı, en çok 120 karakter olmalı ve sonunda / olmamalı.";
    if (b.length > MAX_URL || !url.startsWith("https://") || url.endsWith("/"))
      throw new Invalid(Field.BASE_URL, -1, rule);
    // Stricter than §3.2 so the bracelet never builds a broken request line: a host is required
    // and the address is plain printable ASCII without spaces.
    if (url.length() == "https://".length() || !printableAscii(b))
      throw new Invalid(Field.BASE_URL, -1, rule + " Boşluk ve Türkçe harf kullanma.");
    return b;
  }

  static byte[] token(String token) {   // package: SetupQr
    byte[] b = utf8(token);
    if (b.length < MIN_TOKEN || b.length > MAX_TOKEN || !printableAscii(b)) {
      Arrays.fill(b, (byte) 0);
      throw new Invalid(
          Field.TOKEN, -1,
          "Belirteç 32 ile 128 karakter arasında olmalı; boşluk ve Türkçe harf içermemeli.");
    }
    return b;
  }

  private static byte[] rootCa(String pem) {
    byte[] b = utf8(pem);
    if (b.length < MIN_CA || b.length > MAX_CA)
      throw new Invalid(
          Field.ROOT_CA, -1,
          "Kök sertifika 128 ile 2800 bayt arasında olmalı; şu an " + b.length + " bayt.");
    // Stricter than §3.2 (BEGIN only): a cut-off paste without END never parses on the bracelet.
    if (!pem.contains(PEM_BEGIN) || !pem.contains(PEM_END))
      throw new Invalid(
          Field.ROOT_CA, -1,
          "Kök sertifika PEM biçiminde olmalı: -----BEGIN CERTIFICATE----- ile başlayan metin.");
    return b;
  }

  private static byte[] userName(String name) {
    byte[] b = utf8(name);
    if (b.length > MAX_NAME)
      throw new Invalid(Field.USER_NAME, -1, "Kullanıcı adı en çok 32 bayt olmalı; daha kısa yaz.");
    if (hasControl(name))
      throw new Invalid(Field.USER_NAME, -1, "Kullanıcı adında satır sonu veya kontrol karakteri olmamalı.");
    return b;
  }

  private static boolean hasControl(String s) {
    for (int i = 0; i < s.length(); i++) if (Character.isISOControl(s.charAt(i))) return true;
    return false;
  }

  private static byte[] u8(int v, int min, int max, Field f, String message) {
    if (v < min || v > max) throw new Invalid(f, -1, message);
    return new byte[] {(byte) v};
  }

  private static boolean printableAscii(byte[] b) {
    for (byte x : b) if (x < 0x21 || x > 0x7E) return false;
    return true;
  }

  private static byte[] utf8(String s) {
    return s == null ? null : s.getBytes(StandardCharsets.UTF_8);
  }

  private static void tlv(ByteArrayOutputStream out, int type, byte[] value) {
    out.write(type);
    out.write(value.length & 0xFF);
    out.write((value.length >>> 8) & 0xFF);
    out.write(value, 0, value.length);
  }

  // ---- Frames --------------------------------------------------------------------------------

  /** IEEE CRC32 (zlib), the checksum carried by BEGIN. */
  public static long crc32(byte[] data) {
    CRC32 c = new CRC32();
    c.update(data, 0, data.length);
    return c.getValue();
  }

  /** DATA payload that fits one write at the negotiated ATT MTU: 17 at MTU 23, 240 at MTU 247. */
  public static int dataPayloadForMtu(int mtu) {
    return Math.max(
        DEFAULT_DATA_PAYLOAD, Math.min(MAX_DATA_PAYLOAD, mtu - ATT_WRITE_HEADER - DATA_HEADER));
  }

  public static byte[] begin(byte[] blob) {
    checkBlob(blob);
    long crc = crc32(blob);
    return new byte[] {
      FRAME_BEGIN,
      (byte) blob.length,
      (byte) (blob.length >>> 8),
      (byte) crc,
      (byte) (crc >>> 8),
      (byte) (crc >>> 16),
      (byte) (crc >>> 24)
    };
  }

  public static byte[] data(byte[] blob, int offset, int length) {
    if (blob == null
        || offset < 0
        || length < 1
        || length > MAX_DATA_PAYLOAD
        || offset + length > blob.length
        || offset > 0xFFFF) throw new IllegalArgumentException("DATA çerçevesi geçersiz.");
    byte[] f = new byte[DATA_HEADER + length];
    f[0] = FRAME_DATA;
    f[1] = (byte) offset;
    f[2] = (byte) (offset >>> 8);
    System.arraycopy(blob, offset, f, DATA_HEADER, length);
    return f;
  }

  public static byte[] commit() {
    return new byte[] {FRAME_COMMIT};
  }

  public static byte[] abort() {
    return new byte[] {FRAME_ABORT};
  }

  /** BEGIN, DATA… (each {@code payload} bytes, the last one shorter), COMMIT. */
  public static List<byte[]> frames(byte[] blob, int payload) {
    checkBlob(blob);
    if (payload < 1 || payload > MAX_DATA_PAYLOAD)
      throw new IllegalArgumentException("DATA yükü 1 ile 240 bayt arasında olmalı.");
    List<byte[]> f = new ArrayList<>(3 + blob.length / payload);
    f.add(begin(blob));
    for (int offset = 0; offset < blob.length; offset += payload)
      f.add(data(blob, offset, Math.min(payload, blob.length - offset)));
    f.add(commit());
    return Collections.unmodifiableList(f);
  }

  private static void checkBlob(byte[] blob) {
    if (blob == null || blob.length < MIN_BYTES || blob.length > MAX_BYTES)
      throw new IllegalArgumentException("Kurulum verisi 8 ile 3072 bayt arasında olmalı.");
  }

  // ---- Result --------------------------------------------------------------------------------

  /** Spoken Turkish meaning of a {@code SETUP_RESULT} code. */
  public static String resultMessage(int code) {
    switch (code) {
      case RESULT_SAVED:
        return "Ayarlar bilekliğe kaydedildi. Bileklik şimdi kablosuz ağı ve sunucuyu deniyor;"
            + " sonucu bir dakika içinde söyleyecek.";
      case RESULT_LINK_OK:
        return "Kurulum tamam: bileklik kablosuz ağa ve sunucuya bağlandı. Artık telefonsuz çalışır.";
      case RESULT_LINK_MISSING:
        return "Bileklik bağlantıyı deneyemedi: kablosuz ağ ya da sunucu bilgisi eksik. Eksik alanı"
            + " doldurup yeniden gönder.";
      case RESULT_LINK_NO_NETWORK:
        return "Bileklik kablosuz ağı bulamadı. Ağ adını harfi harfine kontrol et. Bileklik yalnız"
            + " 2,4 GHz ağlara bağlanır; modemde 2,4 GHz açık olmalı.";
      case RESULT_LINK_BAD_PASSWORD:
        return "Kablosuz ağ şifresi kabul edilmedi. Şifreyi yeniden yazıp gönder.";
      case RESULT_LINK_WIFI_FAILED:
        return "Bileklik kablosuz ağa bağlanamadı. Bilekliği modeme yaklaştırıp yeniden gönder.";
      case RESULT_LINK_NO_ADDRESS:
        return "Bileklik sunucu adresini bulamadı. Sunucu adresini kontrol et.";
      case RESULT_LINK_UNREACHABLE:
        return "Bileklik sunucuya ulaşamadı. Sunucunun açık olduğunu ve adresteki port numarasını"
            + " kontrol et.";
      case RESULT_LINK_CERTIFICATE:
        return "Sunucunun sertifikası doğrulanamadı. Kök sertifika yanlış: sunucunun kök sertifikasını"
            + " seçip yeniden gönder.";
      case RESULT_LINK_TOKEN:
        return "Sunucu cihaz belirtecini kabul etmedi. Sunucudaki belirteçle aynısını yazıp yeniden"
            + " gönder.";
      case RESULT_LINK_SERVER_ERROR:
        // Also a server that slows down after many wrong tokens (429); the settings are saved by now.
        return "Ayarlar kaydedildi; sunucuya ulaşıldı ama sunucu hata verdi. Bir dakika bekleyip"
            + " bilekliği yeniden dene; yine olmazsa sunucu yazılımını güncelle.";
      case RESULT_WINDOW_CLOSED:
        return "Bilekliğin kurulum penceresi kapalı. Bilekliği STOP düğmesini basılı tutarak aç"
            + " ya da bilekliğe “kurulum kipini aç” de. Sonra 5 dakika içinde yeniden gönder.";
      case RESULT_FRAME:
        return "Aktarım yarıda bozuldu. Bileklik yakındayken yeniden gönder.";
      case RESULT_CRC:
        return "Ayarlar bilekliğe bozuk ulaştı. Yeniden gönder.";
      case RESULT_INVALID:
        return "Bileklik bazı ayarları geçersiz buldu; ayarlar kaydedilmedi. Alanları kontrol"
            + " et; sürerse bileklik yazılımını güncelle.";
      case RESULT_TOO_LARGE:
        return "Ayarlar bileklik için çok büyük. Daha kısa bir kök sertifika seç ya da Wi-Fi ağı"
            + " sayısını azalt.";
      case RESULT_STORAGE:
        return "Bileklik ayarları belleğine yazamadı. Bilekliği kapatıp aç, sonra yeniden gönder.";
      default:
        return "Bileklikten bilinmeyen kurulum sonucu geldi: " + code + ". Yeniden gönder.";
    }
  }

  private SetupBlob() {}
}
