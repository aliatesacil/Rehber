package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HashMap;
import java.util.Map;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.net.ssl.SSLSocketFactory;
import org.junit.Test;

public class ServerVaultTest {
  static final String URL = "https://rehber.ornek.org";
  static final String TOKEN = "0123456789abcdef0123456789abcdef+/;=";

  /** Same AES-GCM as the phone, with a software key instead of Android Keystore. */
  static final class SoftSealer implements ServerVault.Sealer {
    SecretKey key;
    int deletes;

    @Override
    public ServerVault.Sealed seal(byte[] plain, byte[] aad) throws GeneralSecurityException {
      if (key == null) {
        KeyGenerator g = KeyGenerator.getInstance("AES");
        g.init(256);
        key = g.generateKey();
      }
      byte[] iv = new byte[12];
      new SecureRandom().nextBytes(iv);
      Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
      c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv));
      c.updateAAD(aad);
      return new ServerVault.Sealed(iv, c.doFinal(plain));
    }

    @Override
    public byte[] open(byte[] iv, byte[] ciphertext, byte[] aad) throws GeneralSecurityException {
      if (key == null) throw new GeneralSecurityException("no key");
      Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
      c.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, iv));
      c.updateAAD(aad);
      return c.doFinal(ciphertext);
    }

    @Override
    public void deleteKey() {
      key = null;
      deletes++;
    }
  }

  static final class MapStore implements ServerVault.Store {
    final Map<String, String> m = new HashMap<>();
    boolean failWrites;

    @Override
    public String get(String key) {
      return m.get(key);
    }

    @Override
    public boolean putAll(Map<String, String> values) {
      if (failWrites) return false;
      for (Map.Entry<String, String> e : values.entrySet()) {
        if (e.getValue() == null) m.remove(e.getKey());
        else m.put(e.getKey(), e.getValue());
      }
      return true;
    }

    @Override
    public boolean clear() {
      m.clear();
      return true;
    }
  }

  @Test
  public void storesTheTokenOnlyEncryptedAndReadsItBack() throws Exception {
    MapStore store = new MapStore();
    SoftSealer sealer = new SoftSealer();
    ServerVault v = new ServerVault(store, sealer);
    assertFalse(v.has());
    assertNull(v.load());

    v.save(URL + "/ ", " " + TOKEN + " ", null);
    assertTrue(v.has());
    assertEquals(URL, store.get(ServerVault.K_URL)); // trimmed, trailing slash dropped
    assertEquals(URL, v.storedBaseUrl());
    for (String value : store.m.values()) assertFalse(value.contains(TOKEN));
    String record = store.get(ServerVault.K_TOKEN);
    assertTrue(record.startsWith("v1."));
    assertNull(store.get(ServerVault.K_CA));

    ServerVault.Entry e = v.load();
    assertEquals(URL, e.baseUrl);
    assertEquals(TOKEN, e.token);
    assertNull(e.rootCaPem);
    assertEquals("rehber.ornek.org", e.host());
  }

  @Test
  public void aSwappedAddressNoLongerOpensTheToken() throws Exception {
    MapStore store = new MapStore();
    ServerVault v = new ServerVault(store, new SoftSealer());
    v.save(URL, TOKEN, null);
    store.m.put(ServerVault.K_URL, "https://baska.ornek.org");
    try {
      v.load();
      fail();
    } catch (ServerVault.Unreadable expected) {
      assertFalse(expected.getMessage().contains(TOKEN));
    }
  }

  @Test
  public void aLostKeyOrDamagedRecordIsUnreadableNotACrash() throws Exception {
    MapStore store = new MapStore();
    SoftSealer sealer = new SoftSealer();
    ServerVault v = new ServerVault(store, sealer);
    v.save(URL, TOKEN, null);
    sealer.key = null; // the keystore lost it (new lock screen, restore …)
    try {
      v.load();
      fail();
    } catch (ServerVault.Unreadable expected) {
      // ok
    }
    v.save(URL, TOKEN, null);
    String good = store.get(ServerVault.K_TOKEN);
    for (String bad :
        new String[] {"", "v2." + good.substring(3), "v1.abc", "v1.!!!.???", good.substring(0, good.length() - 4)}) {
      store.m.put(ServerVault.K_TOKEN, bad);
      try {
        v.load();
        if (!bad.isEmpty()) fail(bad);
      } catch (ServerVault.Unreadable expected) {
        // ok
      }
    }
  }

  @Test
  public void clearRemovesEverythingAndTheKey() throws Exception {
    MapStore store = new MapStore();
    SoftSealer sealer = new SoftSealer();
    ServerVault v = new ServerVault(store, sealer);
    v.save(URL, TOKEN, RootCerts.ISRG_ROOT_X1);
    assertNotNull(store.get(ServerVault.K_CA));
    assertTrue(v.clear());
    assertFalse(v.has());
    assertTrue(store.m.isEmpty());
    assertEquals(1, sealer.deletes);
    assertNull(v.load());
  }

  /** A keystore that throws ProviderException (a RuntimeException), as on some phones. */
  static final class BrokenSealer implements ServerVault.Sealer {
    boolean failSeal, failOpen, failDelete;
    final SoftSealer real = new SoftSealer();

    @Override
    public ServerVault.Sealed seal(byte[] plain, byte[] aad) throws GeneralSecurityException {
      if (failSeal) throw new java.security.ProviderException("Keystore operation failed");
      return real.seal(plain, aad);
    }

    @Override
    public byte[] open(byte[] iv, byte[] ciphertext, byte[] aad) throws GeneralSecurityException {
      if (failOpen) throw new java.security.ProviderException("Keystore operation failed");
      return real.open(iv, ciphertext, aad);
    }

    @Override
    public void deleteKey() {
      if (failDelete) throw new IllegalStateException("keystore gone");
      real.deleteKey();
    }
  }

  @Test
  public void aThrowingKeystoreNeverCrashesAndDeleteAlwaysWorks() throws Exception {
    MapStore store = new MapStore();
    BrokenSealer sealer = new BrokenSealer();
    ServerVault v = new ServerVault(store, sealer);
    v.save(URL, TOKEN, null);

    sealer.failOpen = true;
    try {
      v.load();
      fail();
    } catch (ServerVault.Unreadable expected) {
      // the screen opens and offers "sil"
    }

    sealer.failDelete = true;
    assertTrue(v.clear());          // the record goes even though the key cannot be deleted
    assertFalse(v.has());
    assertTrue(store.m.isEmpty());
    assertNull(v.load());

    sealer.failSeal = true;
    try {
      v.save(URL, TOKEN, null);
      fail();
    } catch (GeneralSecurityException expected) {
      assertTrue(store.m.isEmpty()); // nothing half-written
    }
  }

  @Test
  public void aThrowingStoreIsUnreadableNotACrash() {
    ServerVault.Store broken =
        new ServerVault.Store() {
          @Override
          public String get(String key) {
            throw new ClassCastException("not a string");
          }

          @Override
          public boolean putAll(Map<String, String> values) {
            throw new IllegalStateException("disk");
          }

          @Override
          public boolean clear() {
            throw new IllegalStateException("disk");
          }
        };
    BrokenSealer sealer = new BrokenSealer();
    sealer.failDelete = true;
    ServerVault v = new ServerVault(broken, sealer);
    assertTrue(v.has()); // something is there: load says it is unreadable, "sil" is offered
    try {
      v.load();
      fail();
    } catch (ServerVault.Unreadable expected) {
      // ok
    }
    assertFalse(v.clear()); // reported as not cleared, but no exception
  }

  @Test
  public void aStoreThatCannotWriteIsAnError() {
    MapStore store = new MapStore();
    store.failWrites = true;
    try {
      new ServerVault(store, new SoftSealer()).save(URL, TOKEN, null);
      fail();
    } catch (GeneralSecurityException expected) {
      assertTrue(store.m.isEmpty());
    }
  }

  @Test
  public void baseUrlRules() {
    assertEquals(URL, ServerVault.checkBaseUrl(URL));
    assertEquals("https://r.ornek.org:8443/rehber", ServerVault.checkBaseUrl(" https://r.ornek.org:8443/rehber// "));
    for (String bad :
        new String[] {
          null, "", "   ", "http://r.ornek.org", "HTTP://r.ornek.org", "ftp://r.ornek.org", "https://",
          "https://kullanici:sifre@r.ornek.org", "https://r.ornek.org?t=1", "https://r.ornek.org#x",
          "https://şehir.ornek.org", "https://r.ornek.org/a b", "r.ornek.org",
          "https://" + "a".repeat(120) + ".org"
        }) {
      try {
        ServerVault.checkBaseUrl(bad);
        fail(bad);
      } catch (IllegalArgumentException e) {
        assertFalse(e.getMessage().isEmpty());
      }
    }
  }

  @Test
  public void tokenRulesNeverEchoTheValue() {
    byte[] ok = ServerVault.checkToken(TOKEN);
    assertEquals(TOKEN, new String(ok, StandardCharsets.US_ASCII));
    assertEquals(32, ServerVault.checkToken("a".repeat(32)).length);
    assertEquals(128, ServerVault.checkToken("a".repeat(128)).length);
    for (String bad :
        new String[] {null, "", "a".repeat(31), "a".repeat(129), "kısa-belirteç-" + "x".repeat(30), "a b".repeat(15)}) {
      try {
        ServerVault.checkToken(bad);
        fail(bad);
      } catch (IllegalArgumentException e) {
        if (bad != null && !bad.isEmpty()) assertFalse(e.getMessage().contains(bad));
      }
    }
  }

  @Test
  public void recordFormat() {
    byte[] iv = new byte[12], ct = new byte[17];
    Arrays.fill(iv, (byte) 1);
    Arrays.fill(ct, (byte) 2);
    String r = ServerVault.encodeRecord(iv, ct);
    assertTrue(r.matches("v1\\.[A-Za-z0-9+/]+\\.[A-Za-z0-9+/]+"));
    byte[][] back = ServerVault.decodeRecord(r);
    assertArrayEquals(iv, back[0]);
    assertArrayEquals(ct, back[1]);
    assertNull(ServerVault.decodeRecord(null));
    assertNull(ServerVault.decodeRecord("v1." + "AAAA"));
    assertNull(ServerVault.decodeRecord(ServerVault.encodeRecord(new byte[16], new byte[17]) + ".x"));
    for (byte[][] bad : new byte[][][] {{new byte[11], ct}, {new byte[17], ct}, {iv, new byte[16]}, {null, ct}}) {
      try {
        ServerVault.encodeRecord(bad[0], bad[1]);
        fail();
      } catch (IllegalArgumentException expected) {
        // ok
      }
    }
    assertArrayEquals(
        "rehber-vault-v1|https://a.org".getBytes(StandardCharsets.US_ASCII),
        ServerVault.aad("https://a.org"));
  }

  @Test
  public void pinnedTrustOnlyForAPrivateRoot() throws Exception {
    assertFalse(PinnedTrust.needsPin(null));
    assertFalse(PinnedTrust.needsPin("  "));
    assertFalse(PinnedTrust.needsPin(RootCerts.ISRG_ROOT_X1.replace("\n", "\r\n") + "\n\n"));
    String privateCa;
    try (InputStream in = getClass().getResourceAsStream("/settings-test-ca.pem")) {
      privateCa = new String(in.readAllBytes(), StandardCharsets.US_ASCII);
    }
    assertTrue(PinnedTrust.needsPin(privateCa));
    assertEquals(1, PinnedTrust.certificates(privateCa).length);
    SSLSocketFactory f = PinnedTrust.socketFactory(privateCa);
    assertNotNull(f);
    assertEquals(2, PinnedTrust.certificates(privateCa + RootCerts.ISRG_ROOT_X1).length);
    for (String bad :
        new String[] {null, "", "metin", SetupBlob.PEM_BEGIN + "\nAAAA\n" + SetupBlob.PEM_END + "\n"}) {
      try {
        PinnedTrust.certificates(bad);
        fail(bad);
      } catch (IllegalArgumentException e) {
        assertFalse(e.getMessage().isEmpty());
      }
    }
  }
}
