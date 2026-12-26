package org.rehber.bileklik;

import java.net.URI;
import java.net.URISyntaxException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.Arrays;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * The phone's copy of the user's own REHBER server address and device token, kept only when the
 * user chooses "Bu telefondan yönet" (docs/architecture/TELEFONSUZ_AJAN.md §4.15). Pure Java: the
 * encryption ({@link Sealer}) and the storage ({@link Store}) are injected, so JVM tests use fakes
 * and the phone uses an AES-GCM key in Android Keystore ({@link DeviceVault}).
 *
 * <p>Stored values: the base URL in plain text (it is not secret and the setup screen already
 * remembers it), the token only as {@code v1.<base64 IV>.<base64 ciphertext+tag>} sealed with the
 * base URL as associated data, so a swapped address no longer opens the token. An optional root
 * certificate (PEM, not secret) pins the TLS trust for a self-signed server ({@link PinnedTrust}).
 * Nothing here logs, and no message ever contains the token.
 */
final class ServerVault {
  static final String K_VERSION = "vault_version", K_URL = "vault_base_url",
      K_TOKEN = "vault_token", K_CA = "vault_root_ca";
  static final String VERSION = "1";
  static final String RECORD_PREFIX = "v1.";
  /** GCM nonce sizes the Keystore may hand back (12 is the usual one). */
  static final int MIN_IV = 12, MAX_IV = 16, GCM_TAG_BYTES = 16;
  private static final byte[] AAD_PREFIX = "rehber-vault-v1|".getBytes(StandardCharsets.US_ASCII);

  /** Encrypts and decrypts with a key that never leaves its keystore. */
  interface Sealer {
    /** Fresh IV per call; the key is created on first use. */
    Sealed seal(byte[] plain, byte[] aad) throws GeneralSecurityException;

    byte[] open(byte[] iv, byte[] ciphertext, byte[] aad) throws GeneralSecurityException;

    /** Forgets the key (best effort). */
    void deleteKey();
  }

  static final class Sealed {
    final byte[] iv, ciphertext;

    Sealed(byte[] iv, byte[] ciphertext) {
      this.iv = iv;
      this.ciphertext = ciphertext;
    }
  }

  /** Key/value storage that writes synchronously (SharedPreferences.commit on the phone). */
  interface Store {
    String get(String key);

    /** Writes every pair at once; a {@code null} value removes that key. False if not written. */
    boolean putAll(Map<String, String> values);

    boolean clear();
  }

  /** A stored server: the address, the token and an optional pinned root certificate. */
  static final class Entry {
    final String baseUrl, token, rootCaPem;

    Entry(String baseUrl, String token, String rootCaPem) {
      this.baseUrl = baseUrl;
      this.token = token;
      this.rootCaPem = rootCaPem;
    }

    /** Host for display; never the token. */
    String host() {
      return hostOf(baseUrl);
    }
  }

  /** The stored record exists but can no longer be read (key lost, data damaged). */
  static final class Unreadable extends Exception {
    Unreadable() {
      super(
          "Bu telefondaki sunucu bilgisi okunamadı; telefonun anahtar deposu değişmiş olabilir."
              + " Bilgiyi silip yeniden bağlan.");
    }
  }

  private final Store store;
  private final Sealer sealer;

  ServerVault(Store store, Sealer sealer) {
    this.store = store;
    this.sealer = sealer;
  }

  /** True when an address and a token record are stored (without decrypting). */
  boolean has() {
    try {
      String url = store.get(K_URL), token = store.get(K_TOKEN);
      return url != null && !url.isEmpty() && token != null && !token.isEmpty();
    } catch (RuntimeException e) {
      return true; // something is there but unreadable: load() says so and "sil" removes it
    }
  }

  /** The stored address without decrypting anything, or null. */
  String storedBaseUrl() {
    String url = store.get(K_URL);
    return url == null || url.isEmpty() ? null : url;
  }

  /**
   * Validates and stores. {@code rootCaPem} may be null (system and Let's Encrypt roots). Throws
   * {@link IllegalArgumentException} with a speakable Turkish message for bad input, or {@link
   * GeneralSecurityException} if the keystore refused.
   */
  void save(String baseUrl, String token, String rootCaPem) throws GeneralSecurityException {
    String url = checkBaseUrl(baseUrl);
    byte[] plain = checkToken(token);
    String ca = rootCaPem == null || rootCaPem.trim().isEmpty() ? null : SetupBlob.normalizePem(rootCaPem);
    Sealed s;
    try {
      s = sealer.seal(plain, aad(url));
    } catch (RuntimeException keystore) {
      // Some phones' keystores throw ProviderException and the like: a refusal, not a crash.
      throw new GeneralSecurityException("keystore", keystore);
    } finally {
      Arrays.fill(plain, (byte) 0);
    }
    Map<String, String> values = new LinkedHashMap<>();
    values.put(K_VERSION, VERSION);
    values.put(K_URL, url);
    values.put(K_TOKEN, encodeRecord(s.iv, s.ciphertext));
    values.put(K_CA, ca);
    boolean written;
    try {
      written = store.putAll(values);
    } catch (RuntimeException e) {
      written = false;
    }
    if (!written) throw new GeneralSecurityException("store");
  }

  /** The stored entry, null when nothing is stored, or {@link Unreadable}. */
  Entry load() throws Unreadable {
    if (!has()) return null;
    String url;
    byte[][] parts;
    try {
      url = store.get(K_URL);
      parts = decodeRecord(store.get(K_TOKEN));
      if (parts == null || url == null || !VERSION.equals(store.get(K_VERSION))) throw new Unreadable();
    } catch (RuntimeException e) {
      throw new Unreadable();
    }
    byte[] plain = null;
    try {
      plain = sealer.open(parts[0], parts[1], aad(url));
      String token = new String(plain, StandardCharsets.UTF_8);
      checkBaseUrl(url);
      byte[] check = checkToken(token);
      Arrays.fill(check, (byte) 0);
      String ca = store.get(K_CA);
      return new Entry(url, token, ca == null || ca.isEmpty() ? null : ca);
    } catch (GeneralSecurityException | RuntimeException e) {
      // RuntimeException: a broken keystore (ProviderException on some phones) is "unreadable",
      // so the screen still opens and offers "sil".
      throw new Unreadable();
    } finally {
      if (plain != null) Arrays.fill(plain, (byte) 0);
    }
  }

  /**
   * Removes the stored record first, then the key. A keystore that throws cannot stop the record
   * from being deleted. True if the storage was cleared.
   */
  boolean clear() {
    boolean ok;
    try {
      ok = store.clear();
    } catch (RuntimeException e) {
      ok = false;
    }
    try {
      sealer.deleteKey();
    } catch (RuntimeException brokenKeystore) {
      // The record is gone; a leftover key opens nothing.
    }
    return ok;
  }

  // ---- Pure rules (unit-tested) --------------------------------------------------------------

  /**
   * Trimmed address without trailing slashes, or {@link IllegalArgumentException} (Turkish). Same
   * rule as the bracelet (https, ≤ 120 printable ASCII characters, a host), plus no user name, query
   * or fragment, so the token is only ever sent to the plain server address.
   */
  static String checkBaseUrl(String raw) {
    if (raw == null || raw.trim().isEmpty())
      throw new IllegalArgumentException("Sunucu adresini yaz. https:// ile başlamalı.");
    String url = raw.trim();
    while (url.endsWith("/")) url = url.substring(0, url.length() - 1);
    if (url.regionMatches(true, 0, "http://", 0, 7))
      throw new IllegalArgumentException(
          "Sunucu adresi https:// ile başlamalı. Şifresiz http bağlantısına izin verilmez.");
    SetupBlob.baseUrl(url); // throws SetupBlob.Invalid (an IllegalArgumentException), no value inside
    URI u;
    try {
      u = new URI(url);
    } catch (URISyntaxException e) {
      throw new IllegalArgumentException("Sunucu adresi geçersiz. Örnek: https://sunucu.ornek.org");
    }
    if (!"https".equals(u.getScheme()) || u.getHost() == null || u.getHost().isEmpty())
      throw new IllegalArgumentException("Sunucu adresi geçersiz. Örnek: https://sunucu.ornek.org");
    if (u.getRawUserInfo() != null || u.getRawQuery() != null || u.getRawFragment() != null)
      throw new IllegalArgumentException(
          "Sunucu adresinde kullanıcı adı, ? ya da # olmamalı. Yalnız adres: https://sunucu.ornek.org");
    return url;
  }

  /** Token bytes (32–128 printable ASCII, as in {@link SetupBlob}); the caller wipes them. */
  static byte[] checkToken(String token) {
    if (token == null || token.trim().isEmpty())
      throw new IllegalArgumentException("Cihaz belirtecini yaz ya da sunucu karekodunu tara.");
    return SetupBlob.token(token.trim());
  }

  /** Host (and port) of a checked address, for display. */
  static String hostOf(String baseUrl) {
    try {
      URI u = new URI(baseUrl);
      return u.getPort() > 0 ? u.getHost() + ":" + u.getPort() : u.getHost();
    } catch (URISyntaxException | NullPointerException e) {
      return "";
    }
  }

  static String encodeRecord(byte[] iv, byte[] ciphertext) {
    if (iv == null || iv.length < MIN_IV || iv.length > MAX_IV)
      throw new IllegalArgumentException("IV");
    if (ciphertext == null || ciphertext.length <= GCM_TAG_BYTES)
      throw new IllegalArgumentException("ciphertext");
    Base64.Encoder b = Base64.getEncoder().withoutPadding();
    return RECORD_PREFIX + b.encodeToString(iv) + "." + b.encodeToString(ciphertext);
  }

  /** {iv, ciphertext} or null when the record is not one this version wrote. */
  static byte[][] decodeRecord(String record) {
    if (record == null || !record.startsWith(RECORD_PREFIX)) return null;
    String[] parts = record.substring(RECORD_PREFIX.length()).split("\\.", -1);
    if (parts.length != 2) return null;
    try {
      Base64.Decoder d = Base64.getDecoder();
      byte[] iv = d.decode(parts[0]), ct = d.decode(parts[1]);
      if (iv.length < MIN_IV || iv.length > MAX_IV || ct.length <= GCM_TAG_BYTES) return null;
      return new byte[][] {iv, ct};
    } catch (IllegalArgumentException e) {
      return null;
    }
  }

  /** Associated data: the token record only opens for the address it was stored with. */
  static byte[] aad(String baseUrl) {
    byte[] url = baseUrl.getBytes(StandardCharsets.UTF_8);
    byte[] out = Arrays.copyOf(AAD_PREFIX, AAD_PREFIX.length + url.length);
    System.arraycopy(url, 0, out, AAD_PREFIX.length, url.length);
    return out;
  }
}
