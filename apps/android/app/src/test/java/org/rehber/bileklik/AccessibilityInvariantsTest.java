package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import org.junit.Test;

/**
 * Cheap accessibility invariants of the code-built UI, checked on the sources (lint's XML checks
 * do not see views made in code): screen titles, live regions, labels on icon-only controls,
 * touch targets of at least 48 dp, text that scales with the system font, no deprecated
 * announcements, reduced motion handled in one place. TalkBack itself is not run here.
 */
public class AccessibilityInvariantsTest {
  private static final Map<String, String> SOURCES = load();

  private static Map<String, String> load() {
    File dir = new File("src/main/java/org/rehber/bileklik");
    if (!dir.exists()) dir = new File("app/src/main/java/org/rehber/bileklik");
    File[] files = dir.listFiles((d, n) -> n.endsWith(".java"));
    Map<String, String> out = new LinkedHashMap<>();
    if (files == null) return out;
    Arrays.sort(files);
    for (File f : files) {
      try {
        out.put(f.getName(), new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
      } catch (java.io.IOException e) {
        throw new AssertionError(e);
      }
    }
    return out;
  }

  private static boolean isScreen(String src) {
    return Pattern.compile("\\bextends Activity\\b").matcher(src).find();
  }

  @Test
  public void sourcesAreThere() {
    assertTrue(SOURCES.size() > 50);
    assertTrue(SOURCES.containsKey("PhoneAssistantActivity.java"));
  }

  @Test
  public void everyScreenHasATitleAndALiveRegion() {
    // The launcher screen uses the app label; the router has no window.
    Set<String> noTitle = new HashSet<>(Arrays.asList("MainActivity.java", "QuickActionActivity.java"));
    int screens = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      if (!isScreen(e.getValue())) continue;
      screens++;
      if (e.getKey().equals("QuickActionActivity.java")) continue;
      if (!noTitle.contains(e.getKey()))
        assertTrue(e.getKey() + ": TalkBack names the window by its title", e.getValue().contains("setTitle("));
      assertTrue(
          e.getKey() + ": results need a live region",
          e.getValue().contains("ACCESSIBILITY_LIVE_REGION_POLITE")
              || e.getValue().contains("ACCESSIBILITY_LIVE_REGION_ASSERTIVE"));
    }
    assertTrue(screens >= 8);
  }

  @Test
  public void noDeprecatedOrMotionHeavyCalls() {
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String s = e.getValue();
      assertFalse(e.getKey() + ": announceForAccessibility is deprecated (Android 16)", s.contains("announceForAccessibility("));
      assertFalse(e.getKey() + ": text must never be cut off", s.contains("setEllipsize("));
      if (!e.getKey().equals("Ui.java")) {
        assertFalse(e.getKey() + ": scroll through Ui.scrollIntoView (reduced motion)", s.contains("smoothScrollTo(") || s.contains("smoothScrollBy("));
        assertFalse(e.getKey() + ": no view animations", s.contains(".animate()"));
      }
    }
  }

  @Test
  public void textScalesWithTheSystemFont() {
    Pattern fixed = Pattern.compile("COMPLEX_UNIT_(PX|DIP|PT|MM|IN)");
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      assertFalse(e.getKey(), fixed.matcher(e.getValue()).find());
  }

  @Test
  public void imagesAreLabelledOrHidden() {
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String[] lines = e.getValue().split("\n");
      for (int i = 0; i < lines.length; i++) {
        if (!lines[i].contains("new ImageView(") && !lines[i].contains("new ImageButton(")) continue;
        StringBuilder next = new StringBuilder();
        for (int j = i; j < Math.min(lines.length, i + 10); j++) next.append(lines[j]);
        String w = next.toString();
        assertTrue(
            e.getKey() + ":" + (i + 1) + " image without a description or IMPORTANT_FOR_ACCESSIBILITY_NO",
            w.contains("setContentDescription(") || w.contains("IMPORTANT_FOR_ACCESSIBILITY_NO"));
      }
    }
  }

  @Test
  public void noButtonIsAPictureOnly() {
    // Low vision and a sighted helper read the same word the screen reader says.
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      assertFalse(e.getKey() + " has an icon-only button", e.getValue().contains("new ImageButton("));
  }

  @Test
  public void touchTargetsAreAtLeast48dp() {
    Pattern minH = Pattern.compile("setMin(?:imum)?Height\\((?:ui\\.)?dp\\((?:[^)]*\\?\\s*)?(\\d+)(?:\\s*:\\s*(\\d+))?\\)");
    Pattern square = Pattern.compile("squareButton\\(\\s*\"[^\"]*\",\\s*R\\.drawable\\.\\w+,\\s*(\\d+),");
    Pattern bar = Pattern.compile("addView\\((?:back|close), new LinearLayout\\.LayoutParams\\(ui\\.dp\\((\\d+)\\), ui\\.dp\\((\\d+)\\)\\)");
    int checked = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String s = e.getValue();
      for (Pattern p : new Pattern[] {minH, square, bar}) {
        Matcher m = p.matcher(s);
        while (m.find()) {
          for (int g = 1; g <= m.groupCount(); g++) {
            if (m.group(g) == null) continue;
            checked++;
            assertTrue(e.getKey() + ": " + m.group() + " is under 48 dp", Integer.parseInt(m.group(g)) >= 48);
          }
        }
      }
    }
    assertTrue(checked >= 20);
    // The kit's own controls.
    String ui = SOURCES.get("Ui.java");
    assertTrue(ui.contains("int minH = dp(highContrastLarge ? 74 : 64);"));
    assertTrue(ui.contains("r.setMinimumHeight(dp(72));"));
  }

  @Test
  public void stateIsNeverColourOnly() {
    // Chips and status tiles always carry words; a tone only adds a colour.
    Pattern empty = Pattern.compile("ui\\.(?:chip|stat)\\([^,()]+,\\s*\"\"");
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      assertFalse(e.getKey(), empty.matcher(e.getValue()).find());
    String assistant = SOURCES.get("PhoneAssistantActivity.java");
    for (String role : new String[] {"\"Sen: \"", "\"Duyulan: \"", "\"Asistan: \"", "\"Telefon: \""})
      assertTrue("conversation roles are written out: " + role, assistant.contains(role));
  }

  @Test
  public void listsWithSeveralActionsUseCustomActions() {
    assertTrue(SOURCES.get("AssistantActivity.java").contains("Ui.rowActions("));
    assertTrue(SOURCES.get("MainActivity.java").contains("Ui.rowActions("));
  }

  @Test
  public void theAppsOwnVoiceKnowsWhereItEnds() {
    // Android's permission window cannot be read by the app: before it opens, SelfVoice says so.
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      if (!e.getKey().equals("SelfVoice.java"))
        assertFalse(e.getKey() + ": ask through SelfVoice.ask", Pattern.compile("(?<![\\w.])requestPermissions\\(").matcher(e.getValue()).find());
    // Every dialog is read by it.
    for (Map.Entry<String, String> e : SOURCES.entrySet())
      assertFalse(e.getKey() + ": show dialogs through SelfVoice", Pattern.compile("null\\)\\s*\\.show\\(\\);").matcher(e.getValue()).find());
  }

  /** The text of the call that starts at {@code from} ("ui.button(" …), up to its closing bracket. */
  private static String call(String src, int from) {
    int depth = 0;
    boolean quoted = false;
    for (int i = src.indexOf('(', from); i < src.length(); i++) {
      char c = src.charAt(i);
      if (quoted) {
        if (c == '\\') i++;
        else if (c == '"') quoted = false;
      } else if (c == '"') quoted = true;
      else if (c == '(') depth++;
      else if (c == ')' && --depth == 0) return src.substring(from, i + 1);
    }
    throw new AssertionError("no closing bracket");
  }

  /** WCAG 2.5.3: who says or searches the words on a button must meet them in its spoken name. */
  @Test
  public void theSpokenNameHoldsTheVisibleWords() {
    Pattern title = Pattern.compile("^ui\\.\\w+\\(\\s*\\w+,\\s*\"([^\"]+)\"");
    Pattern dock = Pattern.compile("^ui\\.dockButton\\(\\s*dock,\\s*\"([^\"]+)\",\\s*\"([^\"]+)\"");
    Pattern described = Pattern.compile("^\\s*\\.setContentDescription\\(\\s*\"([^\"]+)\"");
    int checked = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String s = e.getValue();
      for (int at = s.indexOf("ui."); at >= 0; at = s.indexOf("ui.", at + 3)) {
        if (!s.startsWith("ui.button(", at) && !s.startsWith("ui.dockButton(", at)) continue;
        String made = call(s, at);
        String shown = null, spoken = null;
        Matcher d = dock.matcher(made);
        if (d.find()) {
          shown = d.group(1);
          spoken = d.group(2);
        } else {
          Matcher t = title.matcher(made);
          if (!t.find()) continue;
          shown = t.group(1);
          Matcher chained = described.matcher(s.substring(at + made.length()));
          Matcher name = Pattern.compile("(\\w+)\\s*=\\s*$").matcher(s.substring(Math.max(0, at - 60), at));
          if (chained.find()) spoken = chained.group(1);
          else if (name.find()) {
            Matcher later = Pattern.compile("\\b" + name.group(1) + "\\.setContentDescription\\(\\s*\"([^\"]+)\"").matcher(s);
            if (later.find()) spoken = later.group(1);
          }
        }
        if (spoken == null) continue; // the visible text itself is read
        checked++;
        assertTrue(
            e.getKey() + ": \"" + shown + "\" is read as \"" + spoken + "\"",
            TrSpeechNormalizer.trLower(spoken).contains(TrSpeechNormalizer.trLower(shown)));
      }
    }
    assertTrue("" + checked, checked >= 8);
    // Names put together at run time start from the text on the button.
    String arm = SOURCES.get("ArmRecorderActivity.java");
    assertTrue(arm.contains("armButton.setContentDescription(armButton.getText() + "));
    assertTrue(arm.contains("sideButton.setContentDescription(sideButton.getText() + "));
    assertTrue(SOURCES.get("PhoneAssistantActivity.java").contains("talk.getText() + \". Dinliyorum"));
    assertTrue(SOURCES.get("MainActivity.java").contains("remove.setContentDescription(\"Sil: \" + EmergencyPlan.spoken(number))"));
  }

  /** WCAG 2.4.7 and 1.4.11: with a keyboard or a switch one sees where one is. */
  @Test
  public void whatTakesTheFocusShowsIt() {
    String ui = SOURCES.get("Ui.java");
    assertTrue(ui, ui.contains("new LayerDrawable(new Drawable[] {content, focusRing(ring, radiusDp)})"));
    assertEquals("one place makes the touch ripple", 2, ui.split("new RippleDrawable\\(").length);
    Pattern takes = Pattern.compile("(\\w+)\\.setFocusable\\(true\\)|(\\w+) = new (?:CheckBox|RadioButton|Switch)\\(");
    int checked = 0;
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String s = e.getValue();
      Matcher m = takes.matcher(s);
      while (m.find()) {
        checked++;
        String v = m.group(1) != null ? m.group(1) : m.group(2);
        assertTrue(
            e.getKey() + ": " + v + " takes the focus without a ring",
            Pattern.compile("showFocus\\(" + v + "\\b|\\b" + v + "\\.setBackground\\(\\s*(?:ui\\.)?pressable").matcher(s).find());
      }
    }
    assertTrue(checked >= 8);
  }

  /** WCAG 1.3.5: the fields about the user say what they are for; secrets stay out of autofill. */
  @Test
  public void fieldsAboutTheUserSayWhatTheyAreFor() {
    assertTrue(SOURCES.get("WristbandSetupActivity.java").contains("userName.setAutofillHints(View.AUTOFILL_HINT_NAME)"));
    String accounts = SOURCES.get("AssistantActivity.java");
    for (String field : new String[] {"imapUser", "caldavUser"})
      assertTrue(field, accounts.contains(field + ".setAutofillHints(View.AUTOFILL_HINT_EMAIL_ADDRESS, View.AUTOFILL_HINT_USERNAME)"));
    for (String screen : new String[] {"WristbandSetupActivity.java", "AssistantActivity.java", "CellularSetupActivity.java"})
      assertTrue(screen, SOURCES.get(screen).contains("IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS"));
  }

  /** WCAG 3.3.1: a refused entry is marked on its field and the focus goes there. */
  @Test
  public void aRefusedEntryIsMarkedOnItsField() {
    for (Map.Entry<String, String> e : SOURCES.entrySet()) {
      String s = e.getValue();
      if (!s.contains("new EditText(")) continue;
      Matcher m = Pattern.compile("(\\w+)\\)?\\.setError\\((?!null)").matcher(s);
      int marked = 0;
      while (m.find()) {
        marked++;
        assertTrue(
            e.getKey() + ": " + m.group(1) + " is marked but not focused",
            s.substring(m.start(), Math.min(s.length(), m.start() + 260)).contains(".requestFocus()"));
      }
      assertTrue(e.getKey() + ": errors are only said, not shown on the field", marked > 0);
    }
  }

  /** WCAG 3.3.4: what cannot be brought back is asked first. */
  @Test
  public void deletingAsksFirst() {
    String main = SOURCES.get("MainActivity.java");
    for (String gone : new String[] {"labels.remove(", "emergencyContacts.remove("}) {
      int at = main.indexOf(gone);
      assertTrue(gone, at > 0);
      assertEquals(gone + " in one place only", -1, main.indexOf(gone, at + 1));
      assertTrue(gone, main.substring(Math.max(0, at - 500), at).contains("askDelete("));
    }
  }
}
