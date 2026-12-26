package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.junit.Test;

/**
 * The narrowed network rule (TELEFONSUZ_AJAN.md §4.15): INTERNET only for the user's own REHBER
 * server, no cleartext, system roots + ISRG Root X1 and no user CAs, ML Kit's usage-log upload
 * switched off, backups off.
 */
public class NetworkPolicyTest {
  private static String read(String path) throws Exception {
    File f = new File(path);
    if (!f.exists()) f = new File("app/" + path); // run from the Gradle root
    return new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
  }

  private static String withoutComments(String xml) {
    return xml.replaceAll("(?s)<!--.*?-->", "");
  }

  @Test
  public void manifestAllowsNetworkOnlyNarrowly() throws Exception {
    String m = withoutComments(read("src/main/AndroidManifest.xml"));
    assertTrue(m.contains("<uses-permission android:name=\"android.permission.INTERNET\"/>"));
    assertFalse(m.contains("android.permission.INTERNET\" tools:node=\"remove\""));
    assertTrue(m.contains("android:usesCleartextTraffic=\"false\""));
    assertTrue(m.contains("android:networkSecurityConfig=\"@xml/network_security_config\""));
    assertTrue(m.contains("android:allowBackup=\"false\""));
    // ML Kit's datatransport backend is removed: queued usage logs are dropped on the phone.
    assertTrue(
        m.contains(
            "<meta-data android:name=\"backend:com.google.android.datatransport.cct.CctBackendFactory\""
                + " tools:node=\"remove\"/>"));
    // The management screen is internal.
    assertTrue(m.matches("(?s).*<activity android:name=\"\\.AssistantActivity\" android:exported=\"false\".*"));
  }

  @Test
  public void onlyHttpsClientOpensConnections() throws Exception {
    File dir = new File("src/main/java/org/rehber/bileklik");
    if (!dir.exists()) dir = new File("app/src/main/java/org/rehber/bileklik");
    File[] sources = dir.listFiles((d, n) -> n.endsWith(".java"));
    assertNotNull(sources);
    int checked = 0;
    for (File f : sources) {
      String src = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
      checked++;
      if (f.getName().equals("HttpsClient.java")) {
        assertTrue(src.contains(".openConnection()"));
        continue;
      }
      // Every request goes through HttpsClient: https only, the stored server, no redirects.
      for (String banned :
          new String[] {".openConnection(", "HttpURLConnection", "new Socket(", "java.net.http", "okhttp"}) {
        assertFalse(f.getName() + " uses " + banned, src.contains(banned));
      }
    }
    assertTrue(checked > 50);
    String m = withoutComments(read("src/main/AndroidManifest.xml"));
    assertTrue(m.matches("(?s).*<activity android:name=\"\\.PhoneAssistantActivity\" android:exported=\"false\".*"));
    assertTrue(m.matches("(?s).*<activity android:name=\"\\.QuickActionActivity\" android:exported=\"false\".*"));
  }

  /**
   * 11 Dec 2026: every model runs on the user's own server (Gemma); there is no cloud model. No text
   * that is shown or spoken may say otherwise. (Protocol names such as cloud=1 stay as they are.)
   */
  @Test
  public void noTextMentionsACloudModel() throws Exception {
    File dir = new File("src/main");
    if (!dir.exists()) dir = new File("app/src/main");
    String quoted = "\"(?:[^\"\\\\\n]|\\\\.)*\"";
    int checked = 0;
    try (java.util.stream.Stream<java.nio.file.Path> files = Files.walk(dir.toPath())) {
      for (java.nio.file.Path f : (Iterable<java.nio.file.Path>) files::iterator) {
        if (!f.toString().matches(".*\\.(java|xml)")) continue;
        java.util.regex.Matcher m =
            java.util.regex.Pattern.compile(f.toString().endsWith(".xml") ? quoted + "|>[^<]+<" : quoted)
                .matcher(new String(Files.readAllBytes(f), StandardCharsets.UTF_8));
        while (m.find())
          assertFalse(f + ": " + m.group(), TrSpeechNormalizer.trLower(m.group()).contains("bulut"));
        checked++;
      }
    }
    assertTrue(checked > 50);
  }

  @Test
  public void networkSecurityConfigTrustsSystemAndIsrgOnly() throws Exception {
    String c = withoutComments(read("src/main/res/xml/network_security_config.xml"));
    assertTrue(c.contains("<base-config cleartextTrafficPermitted=\"false\">"));
    assertTrue(c.contains("<certificates src=\"system\"/>"));
    assertTrue(c.contains("<certificates src=\"@raw/isrg_root_x1\"/>"));
    assertFalse(c.contains("src=\"user\""));
    assertFalse(c.contains("debug-overrides"));
    assertFalse(c.contains("cleartextTrafficPermitted=\"true\""));
    assertEquals(RootCerts.ISRG_ROOT_X1, read("src/main/res/raw/isrg_root_x1.pem"));
  }
}
