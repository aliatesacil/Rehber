package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.HashSet;
import java.util.Set;
import javax.xml.parsers.DocumentBuilderFactory;
import org.junit.Test;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.NodeList;

/**
 * Launcher shortcuts, Quick Settings tiles and the share / text-selection entry are wired as the
 * code expects: every shortcut goes through the non-exported router with a known action, labels and
 * icons exist, tiles are bound only by the system, only "REHBER ile oku" is open to other apps.
 */
public class OsIntegrationTest {
  private static final String A = "http://schemas.android.com/apk/res/android";

  private static File file(String path) {
    File f = new File(path);
    return f.exists() ? f : new File("app/" + path);
  }

  private static Document xml(String path) throws Exception {
    DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
    f.setNamespaceAware(true);
    return f.newDocumentBuilder().parse(file(path));
  }

  private static String applicationId() throws Exception {
    String g = new String(Files.readAllBytes(file("build.gradle").toPath()), StandardCharsets.UTF_8);
    java.util.regex.Matcher m = java.util.regex.Pattern.compile("applicationId '([^']+)'").matcher(g);
    assertTrue(m.find());
    return m.group(1);
  }

  private static Set<String> strings() throws Exception {
    Set<String> names = new HashSet<>();
    NodeList l = xml("src/main/res/values/strings.xml").getElementsByTagName("string");
    for (int i = 0; i < l.getLength(); i++) names.add(((Element) l.item(i)).getAttribute("name"));
    return names;
  }

  @Test
  public void shortcutsGoThroughTheRouterWithKnownActions() throws Exception {
    Document d = xml("src/main/res/xml/shortcuts.xml");
    NodeList shortcuts = d.getElementsByTagName("shortcut");
    assertEquals(6, shortcuts.getLength());
    Set<String> actions = new HashSet<>();
    Set<String> names = strings();
    String pkg = applicationId();
    for (int i = 0; i < shortcuts.getLength(); i++) {
      Element s = (Element) shortcuts.item(i);
      for (String attr : new String[] {"shortcutShortLabel", "shortcutLongLabel", "shortcutDisabledMessage"}) {
        String v = s.getAttributeNS(A, attr);
        assertTrue(attr, v.startsWith("@string/"));
        assertTrue(v, names.contains(v.substring(8)));
      }
      String icon = s.getAttributeNS(A, "icon");
      assertTrue(icon, file("src/main/res/drawable/" + icon.substring(10) + ".xml").exists());
      Element intent = (Element) s.getElementsByTagName("intent").item(0);
      assertEquals(pkg, intent.getAttributeNS(A, "targetPackage"));
      assertEquals(pkg + ".QuickActionActivity", intent.getAttributeNS(A, "targetClass"));
      String action = QuickActions.fromIntentAction(intent.getAttributeNS(A, "action"));
      assertNotNull(intent.getAttributeNS(A, "action"), action);
      actions.add(action);
      assertEquals(s.getAttributeNS(A, "shortcutId"), action);
    }
    assertEquals(
        new HashSet<>(
            java.util.Arrays.asList(
                QuickActions.READ, QuickActions.ASSISTANT, QuickActions.BRIEFING, QuickActions.COLOR,
                QuickActions.MONEY, QuickActions.SOS)),
        actions);
    // Launchers often show only four: the emergency shortcut is among them.
    for (int i = 0; i < 4; i++)
      if ("sos".equals(((Element) shortcuts.item(i)).getAttributeNS(A, "shortcutId"))) return;
    fail("Acil yardım must be one of the first four shortcuts");
  }

  private static Element component(Document m, String tag, String name) {
    NodeList l = m.getElementsByTagName(tag);
    for (int i = 0; i < l.getLength(); i++) {
      Element e = (Element) l.item(i);
      if (name.equals(e.getAttributeNS(A, "name"))) return e;
    }
    fail("missing " + tag + " " + name);
    return null;
  }

  private static boolean hasAction(Element component, String action) {
    NodeList l = component.getElementsByTagName("action");
    for (int i = 0; i < l.getLength(); i++)
      if (action.equals(((Element) l.item(i)).getAttributeNS(A, "name"))) return true;
    return false;
  }

  @Test
  public void manifestWiring() throws Exception {
    Document m = xml("src/main/AndroidManifest.xml");
    Element main = component(m, "activity", ".MainActivity");
    NodeList meta = main.getElementsByTagName("meta-data");
    boolean shortcuts = false;
    for (int i = 0; i < meta.getLength(); i++) {
      Element e = (Element) meta.item(i);
      shortcuts |= "android.app.shortcuts".equals(e.getAttributeNS(A, "name"))
          && "@xml/shortcuts".equals(e.getAttributeNS(A, "resource"));
    }
    assertTrue(shortcuts);
    assertEquals("false", component(m, "activity", ".QuickActionActivity").getAttributeNS(A, "exported"));
    assertEquals("false", component(m, "activity", ".PhoneAssistantActivity").getAttributeNS(A, "exported"));
    assertEquals("false", component(m, "activity", ".InstantReadActivity").getAttributeNS(A, "exported"));

    Element share = component(m, "activity", ".ShareReadActivity");
    assertEquals("true", share.getAttributeNS(A, "exported"));
    assertTrue(hasAction(share, "android.intent.action.SEND"));
    assertTrue(hasAction(share, "android.intent.action.PROCESS_TEXT"));
    assertFalse("no VIEW: nothing opens files by itself", hasAction(share, "android.intent.action.VIEW"));

    Set<String> names = strings();
    for (String tile : new String[] {".QuickTileService$Read", ".QuickTileService$Assistant"}) {
      Element s = component(m, "service", tile);
      assertEquals("android.permission.BIND_QUICK_SETTINGS_TILE", s.getAttributeNS(A, "permission"));
      assertTrue(hasAction(s, "android.service.quicksettings.action.QS_TILE"));
      String label = s.getAttributeNS(A, "label");
      assertTrue(names.contains(label.substring(8)));
    }

    Element presence = component(m, "service", ".BandPresenceService");
    assertEquals("android.permission.BIND_COMPANION_DEVICE_SERVICE", presence.getAttributeNS(A, "permission"));
    assertTrue(hasAction(presence, "android.companion.CompanionDeviceService"));
    Set<String> permissions = new HashSet<>();
    NodeList perms = m.getElementsByTagName("uses-permission");
    for (int i = 0; i < perms.getLength(); i++) permissions.add(((Element) perms.item(i)).getAttributeNS(A, "name"));
    for (String p :
        new String[] {
          "android.permission.REQUEST_COMPANION_RUN_IN_BACKGROUND",
          "android.permission.REQUEST_COMPANION_PROFILE_WATCH",
          "android.permission.REQUEST_OBSERVE_COMPANION_DEVICE_PRESENCE"
        })
      assertTrue(p, permissions.contains(p));
    assertFalse("no background data for the band", permissions.contains("android.permission.REQUEST_COMPANION_USE_DATA_IN_BACKGROUND"));
    NodeList features = m.getElementsByTagName("uses-feature");
    boolean cdmOptional = false;
    for (int i = 0; i < features.getLength(); i++) {
      Element f = (Element) features.item(i);
      if ("android.software.companion_device_setup".equals(f.getAttributeNS(A, "name")))
        cdmOptional = "false".equals(f.getAttributeNS(A, "required"));
    }
    assertTrue("CDM must never be required", cdmOptional);

    // Exported components are exactly: launcher, share entry, the system-bound services.
    Set<String> exported = new HashSet<>();
    for (String tag : new String[] {"activity", "service", "receiver", "provider"}) {
      NodeList l = m.getElementsByTagName(tag);
      for (int i = 0; i < l.getLength(); i++) {
        Element e = (Element) l.item(i);
        if ("true".equals(e.getAttributeNS(A, "exported"))) exported.add(e.getAttributeNS(A, "name"));
      }
    }
    assertEquals(
        new HashSet<>(
            java.util.Arrays.asList(
                ".MainActivity", ".ShareReadActivity", ".QuickTileService$Read", ".QuickTileService$Assistant",
                ".BandPresenceService")),
        exported);
  }

  /**
   * Android 16 (API 36) as target: compiled and targeted at 36; no opt-out the platform ignores
   * (edge to edge, predictive back, large-screen orientation and resizing limits); the background
   * service's types each have their permission; every screen rides out rotation and a keyboard.
   */
  @Test
  public void targetsApi36() throws Exception {
    String g = new String(Files.readAllBytes(file("build.gradle").toPath()), StandardCharsets.UTF_8);
    assertTrue(g.contains("compileSdk 36"));
    assertTrue(g.contains("targetSdk 36;"));

    for (String style : new String[] {"values", "values-v27", "values-night", "values-night-v27"}) {
      String v =
          new String(Files.readAllBytes(file("src/main/res/" + style + "/styles.xml").toPath()), StandardCharsets.UTF_8);
      assertFalse(style + ": ignored from Android 16", v.contains("windowOptOutEdgeToEdgeEnforcement"));
    }

    Document m = xml("src/main/AndroidManifest.xml");
    Element app = (Element) m.getElementsByTagName("application").item(0);
    assertNotEquals("predictive back stays on", "false", app.getAttributeNS(A, "enableOnBackInvokedCallback"));
    NodeList activities = m.getElementsByTagName("activity");
    for (int i = 0; i < activities.getLength(); i++) {
      Element a = (Element) activities.item(i);
      String name = a.getAttributeNS(A, "name");
      assertNotEquals(name, "false", a.getAttributeNS(A, "enableOnBackInvokedCallback"));
      assertNotEquals(name + ": ignored on large screens", "false", a.getAttributeNS(A, "resizeableActivity"));
      assertEquals(name, "", a.getAttributeNS(A, "maxAspectRatio"));
      assertEquals(name, "", a.getAttributeNS(A, "minAspectRatio"));
      // Phones start in portrait ("Ekran dönsün" in the settings lets them turn: RehberApp); only
      // the invisible router has no orientation.
      if (!".QuickActionActivity".equals(name)) assertEquals(name, "portrait", a.getAttributeNS(A, "screenOrientation"));
    }
    // Turning the phone or connecting a keyboard must not empty a half-filled form, close a page
    // or stop what is running: every screen rides them out.
    for (int i = 0; i < activities.getLength(); i++) {
      Element a = (Element) activities.item(i);
      String name = a.getAttributeNS(A, "name");
      if (".QuickActionActivity".equals(name)) continue;
      java.util.List<String> kept = java.util.Arrays.asList(a.getAttributeNS(A, "configChanges").split("\\|"));
      for (String c :
          new String[] {"orientation", "screenSize", "screenLayout", "smallestScreenSize", "keyboard", "keyboardHidden", "navigation"})
        assertTrue(name + " starts again on " + c, kept.contains(c));
    }

    Set<String> permissions = new HashSet<>();
    NodeList perms = m.getElementsByTagName("uses-permission");
    for (int i = 0; i < perms.getLength(); i++) permissions.add(((Element) perms.item(i)).getAttributeNS(A, "name"));
    String types = component(m, "service", ".RehberLinkService").getAttributeNS(A, "foregroundServiceType");
    assertEquals("connectedDevice|location|microphone", types);
    assertTrue(permissions.contains("android.permission.FOREGROUND_SERVICE"));
    String[][] needs = {
      {"connectedDevice", "android.permission.FOREGROUND_SERVICE_CONNECTED_DEVICE", "android.permission.BLUETOOTH_CONNECT"},
      {"location", "android.permission.FOREGROUND_SERVICE_LOCATION", "android.permission.ACCESS_FINE_LOCATION"},
      {"microphone", "android.permission.FOREGROUND_SERVICE_MICROPHONE", "android.permission.RECORD_AUDIO"},
    };
    for (String[] n : needs) {
      assertTrue(n[0], java.util.Arrays.asList(types.split("\\|")).contains(n[0]));
      assertTrue(n[1], permissions.contains(n[1]));
      assertTrue(n[2], permissions.contains(n[2]));
    }
  }

  /** WCAG 1.3.4 (technique G214): the user can unlock the orientation, and the app says its language. */
  @Test
  public void theUserMayTurnTheScreenAndTheAppIsTurkish() throws Exception {
    String app =
        new String(Files.readAllBytes(file("src/main/java/org/rehber/bileklik/RehberApp.java").toPath()), StandardCharsets.UTF_8);
    assertTrue(app.contains("SCREEN_ORIENTATION_USER"));
    assertTrue(app.contains("SCREEN_ORIENTATION_PORTRAIT"));
    assertTrue(app.contains("setApplicationLocales(") && app.contains("forLanguageTags(\"tr\")"));
    assertEquals(AppMap.Kind.SWITCH, AppMap.Item.ROTATE.kind);
    assertEquals(AppMap.Page.SETTINGS, AppMap.Item.ROTATE.page);
  }
}
