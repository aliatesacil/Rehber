package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;

/**
 * What the sources of both apps must keep, by the control groups of OWASP MASVS
 * (mas.owasp.org/MASVS): STORAGE, CRYPTO, PLATFORM and CODE. The network rules are in
 * NetworkPolicyTest, the exported components in OsIntegrationTest. A source check, not a pentest.
 */
public class SecurityInvariantsTest {
  private static final Map<String, String> SOURCES = new LinkedHashMap<>();

  static {
    load("app", "");
    load("u575-private", "u575-private/");
  }

  private static File dir(String module) {
    for (String root : new String[] {"../", ""}) {
      File f = new File(root + module + "/src/main");
      if (f.isDirectory()) return f;
    }
    throw new AssertionError("no sources of " + module);
  }

  private static String read(File f) {
    try {
      return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
    } catch (java.io.IOException e) {
      throw new AssertionError(e);
    }
  }

  private static void load(String module, String prefix) {
    File[] files = new File(dir(module), "java/org/rehber/bileklik").listFiles((d, n) -> n.endsWith(".java"));
    if (files != null) for (File f : files) SOURCES.put(prefix + f.getName(), read(f));
  }

  private static String statement(String src, int at) {
    return src.substring(at, src.indexOf(';', at) + 1);
  }

  @Test
  public void bothAppsAreRead() {
    assertTrue(SOURCES.size() > 60);
    assertTrue(SOURCES.containsKey("u575-private/UsbRouteLink.java"));
  }

  /** PLATFORM-1: nobody else may change what one of our PendingIntents does. */
  @Test
  public void pendingIntentsCannotBeChanged() {
    int checked = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      assertFalse(e.getKey(), e.getValue().contains("FLAG_MUTABLE"));
      Matcher m = Pattern.compile("PendingIntent\\s*\\.get(?:Activity|Activities|Broadcast|Service|ForegroundService)\\(").matcher(e.getValue());
      while (m.find()) {
        checked++;
        assertTrue(e.getKey(), statement(e.getValue(), m.start()).contains("FLAG_IMMUTABLE"));
      }
    }
    assertTrue(checked >= 9);
  }

  /**
   * Android adds the device to its USB answer only when the PendingIntent may be changed, which ours
   * never is: the answer is matched to the device that was asked for, and never waited for twice.
   */
  @Test
  public void theUsbAnswerDoesNotExpectADevice() {
    for (String module : new String[] {"", "u575-private/"}) {
      String src = SOURCES.get(module + "UsbRouteLink.java");
      assertFalse(module, src.contains("EXTRA_DEVICE"));
      assertTrue(module, src.contains("manager.hasPermission(device)"));
      assertFalse("an unanswered question must not block the next try", src.contains("active != null || pending != null"));
      String main = SOURCES.get(module + "MainActivity.java");
      String pause = main.substring(main.indexOf("protected void onPause()"), main.indexOf("super.onPause()"));
      assertTrue("Android's question pauses the screen", pause.contains("usbRoute.pause()"));
    }
  }

  /**
   * PLATFORM-1: a receiver registered in code is closed to other apps on every Android version (the
   * framework flag exists only from 33 on; ContextCompat guards older ones with a permission). The one
   * open receiver hears Android's own protected broadcast (bonding).
   */
  @Test
  public void receiversAreClosedToOtherApps() {
    int checked = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      Matcher m = Pattern.compile("(\\w+)\\s*\\.registerReceiver\\(").matcher(e.getValue());
      while (m.find()) {
        checked++;
        String call = statement(e.getValue(), m.start());
        if (e.getKey().endsWith("BleLink.java")) {
          assertTrue(e.getKey(), e.getValue().contains("new IntentFilter(BluetoothDevice.ACTION_BOND_STATE_CHANGED)"));
          continue;
        }
        assertEquals(e.getKey() + ": " + call, "ContextCompat", m.group(1));
        assertTrue(e.getKey() + ": " + call, call.contains("RECEIVER_NOT_EXPORTED"));
      }
    }
    assertTrue(checked >= 3);
  }

  /** STORAGE-2: nothing is written to the system log, neither words read nor numbers nor places. */
  @Test
  public void nothingIsLogged() {
    Pattern log = Pattern.compile("(?<![\\w.])Log\\.[vdiwe]\\(|android\\.util\\.Log|printStackTrace\\(|System\\.(?:out|err)\\b");
    for (Map.Entry<String, String> e : SOURCES.entrySet()) assertFalse(e.getKey(), log.matcher(e.getValue()).find());
  }

  /** STORAGE-1: files and settings are the app's own; nothing goes to shared storage by itself. */
  @Test
  public void filesStayInTheApp() {
    Pattern open = Pattern.compile("MODE_WORLD_|getExternal(?:Files|Cache|StoragePublic|Storage|Media)\\w*\\(");
    for (Map.Entry<String, String> e : SOURCES.entrySet()) assertFalse(e.getKey(), open.matcher(e.getValue()).find());
    for (String module : new String[] {"app", "u575-private"}) {
      String paths = read(new File(dir(module), "res/xml/file_paths.xml")).replaceAll("(?s)<!--.*?-->", "");
      assertFalse(module, Pattern.compile("<(?:root|external)[\\w-]*path").matcher(paths).find());
      Matcher m = Pattern.compile("\\bpath=\"([^\"]*)\"").matcher(paths);
      int shared = 0;
      while (m.find()) {
        shared++;
        assertTrue(module + ": one folder, not everything: " + m.group(1), m.group(1).matches("\\w+/"));
      }
      assertTrue(module, shared >= 1);
    }
  }

  /** STORAGE-2: neither a cloud backup nor a move to another phone takes the data along. */
  @Test
  public void dataIsNotCopiedOffThePhone() {
    for (String module : new String[] {"app", "u575-private"}) {
      String manifest = read(new File(dir(module), "AndroidManifest.xml"));
      assertTrue(module, manifest.contains("android:allowBackup=\"false\""));
      assertTrue(module, manifest.contains("android:dataExtractionRules=\"@xml/data_extraction_rules\""));
      String rules = read(new File(dir(module), "res/xml/data_extraction_rules.xml"));
      for (String part : new String[] {"cloud-backup", "device-transfer"}) {
        String body = rules.substring(rules.indexOf("<" + part + ">"), rules.indexOf("</" + part + ">"));
        assertFalse(module, body.contains("<include"));
        for (String domain : new String[] {"root", "file", "database", "sharedpref", "external"})
          assertTrue(module + " " + part + " " + domain, body.contains("<exclude domain=\"" + domain + "\""));
      }
    }
  }

  /** CRYPTO-1/2: the server token is sealed with a key that cannot leave the phone's Keystore. */
  @Test
  public void theTokenIsSealedInTheKeystore() {
    String vault = SOURCES.get("DeviceVault.java");
    assertTrue(vault.contains("\"AndroidKeyStore\""));
    boolean gcm = false;
    for (String s : SOURCES.values()) {
      gcm |= s.contains("AES/GCM/NoPadding");
      assertFalse(Pattern.compile("getInstance\\(\"(?:DES|MD5|SHA-?1|AES/ECB|AES)\"").matcher(s).find());
      assertFalse(s.contains("new Random("));
    }
    assertTrue(gcm);
  }

  /** CODE-4 and PLATFORM-2: no web page, no code loaded at run time. */
  @Test
  public void noWebViewAndNoLoadedCode() {
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      for (String banned : new String[] {"WebView", "DexClassLoader", "PathClassLoader", "Runtime.getRuntime().exec", "ProcessBuilder"})
        assertFalse(e.getKey() + ": " + banned, e.getValue().contains(banned));
  }
}
