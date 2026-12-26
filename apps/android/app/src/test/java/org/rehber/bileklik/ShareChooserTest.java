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
 * The app's share sheets never offer REHBER's own share targets: "REHBER ile oku" would only read
 * an emergency message aloud instead of sending it.
 */
public class ShareChooserTest {
  private static final String A = "http://schemas.android.com/apk/res/android";

  private static File file(String path) {
    File f = new File(path);
    return f.exists() ? f : new File("app/" + path);
  }

  private static String source(String name) throws Exception {
    return new String(
        Files.readAllBytes(file("src/main/java/org/rehber/bileklik/" + name).toPath()), StandardCharsets.UTF_8);
  }

  @Test
  public void everyOwnSendTargetIsExcluded() throws Exception {
    DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
    f.setNamespaceAware(true);
    Document m = f.newDocumentBuilder().parse(file("src/main/AndroidManifest.xml"));
    Set<String> sendTargets = new HashSet<>();
    NodeList activities = m.getElementsByTagName("activity");
    for (int i = 0; i < activities.getLength(); i++) {
      Element a = (Element) activities.item(i);
      NodeList actions = a.getElementsByTagName("action");
      for (int j = 0; j < actions.getLength(); j++) {
        String name = ((Element) actions.item(j)).getAttributeNS(A, "name");
        if (name.equals("android.intent.action.SEND") || name.equals("android.intent.action.SEND_MULTIPLE")) {
          String cls = a.getAttributeNS(A, "name");
          sendTargets.add(cls.startsWith(".") ? "org.rehber.bileklik" + cls : cls);
        }
      }
    }
    assertTrue("REHBER ile oku accepts shared text", sendTargets.contains(ShareReadActivity.class.getName()));
    assertEquals(sendTargets, new HashSet<>(ShareChooser.ownTargetNames()));
  }

  @Test
  public void everyChooserGoesThroughTheHelper() throws Exception {
    File dir = file("src/main/java/org/rehber/bileklik");
    File[] sources = dir.listFiles((d, n) -> n.endsWith(".java"));
    assertNotNull(sources);
    for (File s : sources) {
      if (s.getName().equals("ShareChooser.java")) continue;
      String src = new String(Files.readAllBytes(s.toPath()), StandardCharsets.UTF_8);
      assertFalse(s.getName() + " builds a chooser that would offer REHBER ile oku", src.contains("createChooser("));
    }
    assertTrue(source("ShareChooser.java").contains("Intent.EXTRA_EXCLUDE_COMPONENTS"));
    assertTrue(source("EmergencyCenter.java").contains("ShareChooser.create(app, send, \"Acil mesajı paylaş\")"));
    String main = source("MainActivity.java");
    for (String title : new String[] {"Metni paylaş", "Konumumu paylaş", "Rota dosyasını paylaş"})
      assertTrue(title, main.contains("ShareChooser.create(this, send, \"" + title + "\")"));
  }
}
