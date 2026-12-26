package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.SystemClock;
import android.view.View;
import android.widget.TextView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import java.io.File;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;

/** The app moved, read and taught by what is said to "Konuş", on a device (the recogniser itself is not here). */
@RunWith(AndroidJUnit4.class)
public class VoiceUseTest {
  private final Instrumentation in = InstrumentationRegistry.getInstrumentation();
  private MainActivity a;

  @Before
  public void open() {
    new File(in.getTargetContext().getFilesDir(), "adlar/" + LabelBook.FILE).delete();
    a = (MainActivity) in.startActivitySync(
        new Intent(in.getTargetContext(), MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    in.waitForIdleSync();
  }

  @After
  public void close() {
    a.finish();
    new File(a.getFilesDir(), "adlar/" + LabelBook.FILE).delete();
  }

  /** Says it and returns the last message, which is what is spoken. */
  private String say(String words) {
    in.runOnMainSync(() -> a.dispatchVoiceCommand(VoiceCommandParser.parse(words), words));
    in.waitForIdleSync();
    SystemClock.sleep(250);
    return message();
  }

  private String message() {
    String[] out = {""};
    in.runOnMainSync(() -> {
      for (View v : ScreenStops.of(a.getWindow().getDecorView()))
        if (v.isClickable() && !(v instanceof TextView) && out[0].isEmpty() && !ScreenStops.name(v).equals("Geri"))
          out[0] = ScreenStops.name(v);
    });
    return out[0];
  }

  private boolean shows(String name) {
    boolean[] out = {false};
    in.runOnMainSync(() -> {
      for (View v : ScreenStops.of(a.getWindow().getDecorView())) out[0] |= ScreenStops.name(v).startsWith(name);
    });
    return out[0];
  }

  private void scanned(String raw) {
    Intent r = new Intent()
        .putExtra(InstantReadActivity.EXTRA_RESULT_KIND, InstantReadActivity.MODE_QR)
        .putExtra(InstantReadActivity.EXTRA_RESULT_TEXT, QrContent.redact(raw))
        .putExtra(InstantReadActivity.EXTRA_RESULT_SPEECH, QrContent.describe(raw).speech)
        .putExtra(InstantReadActivity.EXTRA_RESULT_LABEL_KEY, LabelBook.keyOf(raw));
    in.runOnMainSync(() -> a.onActivityResult(MainActivity.INSTANT_READ, Activity.RESULT_OK, r));
    in.waitForIdleSync();
    SystemClock.sleep(250);
  }

  /** Every switch of the app × what is said × how it is: never turned the wrong way, always answered. */
  @Test
  public void switchesGoTheWayThatIsSaid() throws Exception {
    android.app.UiAutomation ui = in.getUiAutomation();
    String app = a.getPackageName();
    for (String p : new String[] {
        "RECORD_AUDIO", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "POST_NOTIFICATIONS", "BLUETOOTH_CONNECT", "BLUETOOTH_SCAN"})
      ui.grantRuntimePermission(app, "android.permission." + p);
    ui.executeShellCommand("cmd location set-location-enabled true").close();
    SystemClock.sleep(500);
    java.lang.reflect.Method isOn = MainActivity.class.getDeclaredMethod("isOn", AppMap.Item.class);
    java.lang.reflect.Method set = MainActivity.class.getDeclaredMethod("set", AppMap.Item.class, boolean.class);
    isOn.setAccessible(true);
    set.setAccessible(true);
    String[] ends = {" aç", " kapat", " kapatma", " kapalı mı", ""};
    StringBuilder wrong = new StringBuilder();
    int tried = 0;
    for (AppMap.Item row : AppMap.Item.values()) {
      if (row.kind != AppMap.Kind.SWITCH) continue;
      boolean before = on(isOn, row);
      for (boolean on : new boolean[] {false, true})
        for (int k = 0; k < ends.length; k++) {
          in.runOnMainSync(() -> invoke(set, row, on));
          SystemClock.sleep(150);
          if (on(isOn, row) != on) {
            wrong.append(row).append(" cannot be brought to ").append(on).append(": ").append(message()).append('\n');
            continue;
          }
          String answer = say(row.title + ends[k]);
          // Said alone, "Sessiz mod" flips it; "Ekran dönsün" already says which way.
          boolean flips = SwitchWish.in(row.title).turn == SwitchWish.Turn.FLIP;
          boolean want = k == 0 || (k == 4 ? !flips || !on : k != 1 && on);
          boolean orders = k < 2 || (k == 4 && !flips);
          boolean said = want != on || answer.contains((orders ? "zaten " : "") + (on ? "açık." : "kapalı."));
          if (on(isOn, row) != want || answer.isEmpty() || !said)
            wrong.append(row).append(ends[k]).append(on ? " [on]" : " [off]").append(" → ").append(answer).append('\n');
          tried++;
        }
      in.runOnMainSync(() -> invoke(set, row, before));
    }
    assertEquals(wrong.toString(), 0, wrong.length());
    assertEquals(7 * 2 * 5, tried);
  }

  private boolean on(java.lang.reflect.Method isOn, AppMap.Item row) {
    boolean[] out = {false};
    in.runOnMainSync(() -> out[0] = (Boolean) invoke(isOn, row));
    return out[0];
  }

  private Object invoke(java.lang.reflect.Method m, Object... args) {
    try {
      return m.invoke(a, args);
    } catch (ReflectiveOperationException e) {
      throw new AssertionError(e);
    }
  }

  @Test
  public void pagesAreReachedAndExplained() {
    assertEquals("Ayarlar sayfası.", say("ayarları aç"));
    assertTrue(shows("Konuşma hızı"));
    assertTrue(say("bu sayfada ne var").contains("Dokunduğumu söyle"));
    assertEquals("Yol sayfası.", say("yol sayfasını aç"));
    say("geri");
    assertTrue("back on the home page", shows("Yazı oku"));
    assertEquals("Ana sayfadasın.", say("geri dön"));
    assertTrue(say("önceki cümle"), message().length() > 0);
  }

  @Test
  public void aStickerLearnsItsNameAndIsKnownNextTime() {
    String jar = LabelBook.STICKER + "K7QX2M4A", other = LabelBook.STICKER + "AAAAAAAA";
    assertTrue(say("bunun adı tuz").startsWith("Önce"));
    scanned(jar);
    assertEquals("Boş etiket. " + LabelBook.OFFER, message());
    assertTrue(shows("Eşyaya ad ver"));
    assertTrue(say("bunun adı tuz").startsWith("Kaydettim: tuz"));
    scanned(other);
    assertEquals("Boş etiket. " + LabelBook.OFFER, message());
    scanned(jar);
    assertEquals("Senin verdiğin ad: tuz.", message());
    assertEquals("Adı tuz idi, şeker yaptım.", say("buna şeker de"));
    scanned("WIFI:T:WPA;S:Ev;P:gizli-parola;;");
    assertFalse(message(), message().contains("gizli-parola"));
    assertFalse("the code itself is not kept", shows("gizli-parola"));
  }
}
