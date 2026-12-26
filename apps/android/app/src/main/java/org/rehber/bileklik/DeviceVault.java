package org.rehber.bileklik;

import android.content.Context;
import android.content.SharedPreferences;
import android.os.Build;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.security.GeneralSecurityException;
import java.security.Key;
import java.security.KeyStore;
import java.security.ProviderException;
import java.util.Map;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * The phone side of {@link ServerVault}: an AES-256-GCM key generated inside Android Keystore
 * (never exportable; StrongBox when the phone has it) and a private SharedPreferences file. The app
 * has backups and device transfer turned off ({@code allowBackup="false"},
 * {@code data_extraction_rules.xml}), so neither the record nor the key leaves the phone. Call off
 * the main thread: Keystore operations can take a while.
 */
final class DeviceVault {
  static final String PREFS = "rehber_server_vault";
  static final String KEY_ALIAS = "rehber_server_vault_v1";
  private static final String KEYSTORE = "AndroidKeyStore";
  private static final String TRANSFORMATION = "AES/GCM/NoPadding";

  static ServerVault open(Context context) {
    Context app = context.getApplicationContext();
    return new ServerVault(new PrefsStore(app.getSharedPreferences(PREFS, Context.MODE_PRIVATE)), new KeystoreSealer());
  }

  static final class PrefsStore implements ServerVault.Store {
    private final SharedPreferences prefs;

    PrefsStore(SharedPreferences prefs) {
      this.prefs = prefs;
    }

    @Override
    public String get(String key) {
      return prefs.getString(key, null);
    }

    @Override
    public boolean putAll(Map<String, String> values) {
      SharedPreferences.Editor e = prefs.edit();
      for (Map.Entry<String, String> v : values.entrySet()) {
        if (v.getValue() == null) e.remove(v.getKey());
        else e.putString(v.getKey(), v.getValue());
      }
      return e.commit();
    }

    @Override
    public boolean clear() {
      return prefs.edit().clear().commit();
    }
  }

  static final class KeystoreSealer implements ServerVault.Sealer {
    // Keystore implementations on some phones throw ProviderException (a RuntimeException) for a
    // broken or invalidated key: turned into GeneralSecurityException so callers see a refusal.

    @Override
    public ServerVault.Sealed seal(byte[] plain, byte[] aad) throws GeneralSecurityException {
      try {
        Cipher c = Cipher.getInstance(TRANSFORMATION);
        // Keystore keys require a random IV: the provider picks it, we store it next to the data.
        c.init(Cipher.ENCRYPT_MODE, key(true));
        c.updateAAD(aad);
        byte[] ct = c.doFinal(plain);
        return new ServerVault.Sealed(c.getIV(), ct);
      } catch (RuntimeException e) {
        throw new GeneralSecurityException("keystore", e);
      }
    }

    @Override
    public byte[] open(byte[] iv, byte[] ciphertext, byte[] aad) throws GeneralSecurityException {
      try {
        Cipher c = Cipher.getInstance(TRANSFORMATION);
        c.init(Cipher.DECRYPT_MODE, key(false), new GCMParameterSpec(128, iv));
        c.updateAAD(aad);
        return c.doFinal(ciphertext);
      } catch (RuntimeException e) {
        throw new GeneralSecurityException("keystore", e);
      }
    }

    @Override
    public void deleteKey() {
      try {
        KeyStore ks = KeyStore.getInstance(KEYSTORE);
        ks.load(null);
        if (ks.containsAlias(KEY_ALIAS)) ks.deleteEntry(KEY_ALIAS);
      } catch (GeneralSecurityException | java.io.IOException | RuntimeException e) {
        // Nothing stored refers to it any more; a leftover key opens nothing.
      }
    }

    private static SecretKey key(boolean create) throws GeneralSecurityException {
      KeyStore ks = KeyStore.getInstance(KEYSTORE);
      try {
        ks.load(null);
      } catch (java.io.IOException e) {
        throw new GeneralSecurityException("keystore");
      }
      Key k = ks.getKey(KEY_ALIAS, null);
      if (k instanceof SecretKey) return (SecretKey) k;
      if (!create) throw new GeneralSecurityException("no key");
      if (Build.VERSION.SDK_INT >= 28) {
        try {
          return generate(true);
        } catch (ProviderException | GeneralSecurityException noStrongBox) {
          // No StrongBox (or it refused AES-256): the TEE-backed key below is still non-exportable.
        }
      }
      return generate(false);
    }

    private static SecretKey generate(boolean strongBox) throws GeneralSecurityException {
      KeyGenParameterSpec.Builder b =
          new KeyGenParameterSpec.Builder(
                  KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
              .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
              .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
              .setKeySize(256)
              .setRandomizedEncryptionRequired(true);
      if (strongBox && Build.VERSION.SDK_INT >= 28) b.setIsStrongBoxBacked(true);
      KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KEYSTORE);
      g.init(b.build());
      return g.generateKey();
    }
  }

  private DeviceVault() {}
}
