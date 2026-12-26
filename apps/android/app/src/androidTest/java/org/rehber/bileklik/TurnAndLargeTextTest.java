package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.accessibilityservice.AccessibilityServiceInfo;
import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.content.Context;
import android.content.Intent;
import android.content.res.Configuration;
import android.os.Build;
import android.os.ParcelFileDescriptor;
import android.os.SystemClock;
import android.text.Layout;
import android.view.View;
import android.view.ViewGroup;
import android.view.accessibility.AccessibilityWindowInfo;
import android.widget.EditText;
import android.widget.TextView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import org.junit.After;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * WCAG 2.2 on a running screen: turning the phone (1.3.4) loses nothing, letters twice as large
 * (1.4.4) break no word, and the window says it is Turkish (3.1.1). TalkBack itself is not run.
 */
@RunWith(AndroidJUnit4.class)
public class TurnAndLargeTextTest {
  private final Instrumentation in = InstrumentationRegistry.getInstrumentation();
  private final UiAutomation ui = in.getUiAutomation();
  private final Context c = in.getTargetContext();

  private void shell(String command) throws Exception {
    try (InputStream out = new ParcelFileDescriptor.AutoCloseInputStream(ui.executeShellCommand(command))) {
      while (out.read() != -1) {}
    }
  }

  private void turns(boolean on) {
    c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).edit().putBoolean("screen_turns", on).commit();
  }

  private Activity open(Class<?> screen, Intent extras) {
    Activity a = in.startActivitySync(new Intent(extras).setClass(c, screen).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    settle();
    return a;
  }

  private void settle() {
    in.waitForIdleSync();
    SystemClock.sleep(900);
  }

  private void close(Activity a) {
    in.runOnMainSync(a::finish);
    in.waitForIdleSync();
  }

  private List<TextView> texts(Activity a) {
    List<TextView> out = new ArrayList<>();
    in.runOnMainSync(() -> collect(a.getWindow().getDecorView(), out));
    return out;
  }

  private static void collect(View v, List<TextView> out) {
    if (v.getVisibility() != View.VISIBLE) return;
    if (v instanceof TextView) out.add((TextView) v);
    if (v instanceof ViewGroup) for (int i = 0; i < ((ViewGroup) v).getChildCount(); i++) collect(((ViewGroup) v).getChildAt(i), out);
  }

  private static int orientation(Activity a) {
    return a.getResources().getConfiguration().orientation;
  }

  @After
  public void asItWas() throws Exception {
    turns(false);
    ui.setRotation(UiAutomation.ROTATION_FREEZE_0);
    ui.setRotation(UiAutomation.ROTATION_UNFREEZE);
    shell("settings put system font_scale 1.0");
    SystemClock.sleep(500);
  }

  @Test
  public void turningThePhoneKeepsAHalfFilledForm() {
    turns(false);
    Activity a = open(CellularSetupActivity.class, new Intent());
    EditText apn = null;
    for (TextView t : texts(a)) if (apn == null && t instanceof EditText) apn = (EditText) t;
    final EditText field = apn;
    assertNotNull(field);
    in.runOnMainSync(() -> field.setText("internet"));
    ui.setRotation(UiAutomation.ROTATION_FREEZE_90);
    settle();
    assertEquals("upright until the user unlocks it", Configuration.ORIENTATION_PORTRAIT, orientation(a));
    in.runOnMainSync(() -> RehberApp.setScreenTurns(a, true));
    settle();
    assertEquals(Configuration.ORIENTATION_LANDSCAPE, orientation(a));
    assertFalse("the screen started again", a.isDestroyed());
    assertTrue(texts(a).contains(field));
    assertEquals("internet", field.getText().toString());
    close(a);
  }

  @Test
  public void turningThePhoneKeepsThePage() {
    turns(true);
    Activity a = open(MainActivity.class, new Intent());
    for (TextView t : texts(a))
      if ("Ayarlar".contentEquals(t.getText())) in.runOnMainSync(() -> ((View) t.getParent().getParent()).performClick());
    settle();
    ui.setRotation(UiAutomation.ROTATION_FREEZE_90);
    settle();
    assertEquals(Configuration.ORIENTATION_LANDSCAPE, orientation(a));
    assertFalse(a.isDestroyed());
    boolean there = false;
    for (TextView t : texts(a)) there |= "Ekran dönsün".contentEquals(t.getText());
    assertTrue("the settings are still open", there);
    close(a);
  }

  @Test
  public void theWindowSaysItIsTurkish() {
    if (Build.VERSION.SDK_INT < 34) return; // earlier a window cannot be asked
    AccessibilityServiceInfo info = ui.getServiceInfo();
    info.flags |= AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS;
    ui.setServiceInfo(info);
    Activity a = open(MainActivity.class, new Intent());
    String languages = "";
    for (AccessibilityWindowInfo w : ui.getWindows())
      if (w.getType() == AccessibilityWindowInfo.TYPE_APPLICATION && w.isActive()) languages += w.getLocales().toLanguageTags();
    assertTrue(languages, languages.startsWith("tr"));
    close(a);
  }

  private void whole(Activity a, String screen, StringBuilder broken) {
    for (TextView t : texts(a)) {
      Layout l = t.getLayout();
      if (l == null || t instanceof EditText) continue;
      CharSequence s = l.getText();
      for (int i = 0; i + 1 < l.getLineCount(); i++) {
        int end = l.getLineEnd(i);
        if (end > 0 && end < s.length() && Character.isLetter(s.charAt(end - 1)) && Character.isLetter(s.charAt(end)))
          broken.append(screen).append(": ").append(s, l.getLineStart(i), end).append('/').append(s.subSequence(end, l.getLineEnd(i + 1))).append('\n');
      }
    }
  }

  @Test
  public void noWordIsBroken() throws Exception {
    noWordIsBrokenAt("1.0");
    noWordIsBrokenAt("2.0");
  }

  private void noWordIsBrokenAt(String size) throws Exception {
    ui.grantRuntimePermission(c.getPackageName(), android.Manifest.permission.CAMERA);
    shell("settings put system font_scale " + size);
    SystemClock.sleep(1500);
    StringBuilder broken = new StringBuilder();
    for (AppMap.Page p : AppMap.Page.values()) {
      Activity a = open(MainActivity.class, new Intent());
      assertEquals(Float.parseFloat(size), a.getResources().getConfiguration().fontScale, 0.01f);
      for (AppMap.Page step : path(p))
        for (TextView t : texts(a))
          if (step.title.contentEquals(t.getText()) && t.getParent().getParent() instanceof View && ((View) t.getParent().getParent()).isClickable()) {
            in.runOnMainSync(() -> ((View) t.getParent().getParent()).performClick());
            settle();
            break;
          }
      whole(a, p.name(), broken);
      close(a);
    }
    Class<?>[] screens = {
      InstantReadActivity.class, PhoneAssistantActivity.class, AssistantActivity.class, WristbandSetupActivity.class,
      CellularSetupActivity.class, ArmRecorderActivity.class, EmergencyAlertActivity.class
    };
    for (Class<?> s : screens) {
      Activity a = open(s, new Intent());
      whole(a, s.getSimpleName(), broken);
      close(a);
    }
    Activity a = open(ShareReadActivity.class,
        new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, "Süt. Son tarih 12 Ocak."));
    whole(a, "ShareReadActivity", broken);
    close(a);
    assertEquals("letters x " + size, "", broken.toString());
  }

  private static List<AppMap.Page> path(AppMap.Page p) {
    List<AppMap.Page> out = new ArrayList<>();
    for (; p != AppMap.Page.HOME; p = p.parent) out.add(0, p);
    return out;
  }
}
