package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Rect;
import android.os.SystemClock;
import android.util.Log;
import android.view.View;
import android.widget.EditText;
import android.widget.TextView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * What the thumb learned on the main screen holds on every other one: "Geri" top left, "Konuş"
 * bottom left, "Durdur" bottom right, the screen's name right after "Geri".
 */
@RunWith(AndroidJUnit4.class)
public class OtherScreensTest {
  private final Instrumentation in = InstrumentationRegistry.getInstrumentation();
  private final Context c = in.getTargetContext();
  private final StringBuilder wrong = new StringBuilder();
  private Rect back, talk, stop;

  private Activity open(Class<?> screen, Intent extras) {
    Intent i = new Intent(extras).setClass(c, screen).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    Activity a = in.startActivitySync(i);
    in.waitForIdleSync();
    SystemClock.sleep(700);
    return a;
  }

  private List<View> stops(Activity a) {
    Object[] out = new Object[1];
    in.runOnMainSync(() -> out[0] = ScreenStops.of(a.getWindow().getDecorView()));
    @SuppressWarnings("unchecked")
    List<View> l = (List<View>) out[0];
    return l;
  }

  private Rect place(Activity a, String name) {
    Rect r = null;
    for (View v : stops(a))
      if (v.isClickable() && ScreenStops.name(v).startsWith(name)) {
        r = new Rect();
        v.getGlobalVisibleRect(r);
      }
    return r;
  }

  private void same(String screen, String name, Rect want, Rect got) {
    if (!want.equals(got)) wrong.append(screen).append(": ").append(name).append(' ').append(got).append(" != ").append(want).append('\n');
  }

  private void check(String screen, Activity a, boolean talks, boolean sounds) {
    float dp = c.getResources().getDisplayMetrics().density;
    List<View> all = stops(a);
    int n = 0;
    Set<String> names = new HashSet<>();
    for (View v : all) {
      String name = ScreenStops.name(v);
      Log.i("REHBERMAP", screen + " " + ++n + " " + (ScreenStops.isHeading(v) ? "# " : "") + ScreenStops.speech(v));
      if (!v.isClickable() || v instanceof TextView && ((TextView) v).isTextSelectable() && !(v instanceof EditText)) continue;
      if (!names.add(name)) wrong.append(screen).append(": twice ").append(name).append('\n');
      if (v.getHeight() < 48 * dp - 1 || v.getWidth() < 48 * dp - 1)
        wrong.append(screen).append(": small ").append(name).append('\n');
    }
    if (all.size() < 2 || !ScreenStops.name(all.get(0)).equals("Geri") || !ScreenStops.isHeading(all.get(1)))
      wrong.append(screen).append(": does not start with Geri and its name\n");
    same(screen, "Geri", back, place(a, "Geri"));
    if (talks) same(screen, "Konuş", talk, place(a, "Konuş"));
    if (sounds) same(screen, "Durdur", stop, place(a, "Durdur"));
    in.runOnMainSync(a::finish);
    in.waitForIdleSync();
    SystemClock.sleep(200);
  }

  @Test
  public void theFixedButtonsAreWhereTheMainScreenHasThem() {
    in.getUiAutomation().grantRuntimePermission(c.getPackageName(), android.Manifest.permission.CAMERA);
    in.runOnMainSync(() -> SelfVoice.set(c, false));
    Activity main = open(MainActivity.class, new Intent());
    for (View v : stops(main)) if (ScreenStops.name(v).startsWith("Ayarlar")) in.runOnMainSync(v::performClick);
    in.waitForIdleSync();
    SystemClock.sleep(300);
    back = place(main, "Geri");
    talk = place(main, "Konuş");
    for (View v : stops(main))
      if (ScreenStops.name(v).equals("Konuş")) v.getGlobalVisibleRect(talk);
    stop = place(main, "Durdur");
    in.runOnMainSync(main::finish);

    check("KAMERA", open(InstantReadActivity.class, new Intent()), true, true);
    check("PARA_SAY", open(InstantReadActivity.class,
        new Intent().putExtra(InstantReadActivity.EXTRA_MODE, InstantReadActivity.MODE_MONEY)), true, true);
    check("ASISTAN", open(PhoneAssistantActivity.class, new Intent()), true, true);
    check("PAYLASIM", open(ShareReadActivity.class,
        new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, "Süt. Son tarih 12 Ocak.")), false, true);
    check("HESAPLAR", open(AssistantActivity.class, new Intent()), false, false);
    check("KURULUM", open(WristbandSetupActivity.class, new Intent()), false, false);
    check("ESIM", open(CellularSetupActivity.class, new Intent()), false, false);
    check("KOL", open(ArmRecorderActivity.class, new Intent()), false, false);
    assertEquals("", wrong.toString());
  }

  private static View find(List<View> all, String start) {
    for (View v : all) if (ScreenStops.name(v).startsWith(start) && v.isClickable()) return v;
    throw new AssertionError(start);
  }

  @Test
  public void foldedGroupsOpenAndSayTheirState() {
    in.runOnMainSync(() -> SelfVoice.set(c, false));
    Activity a = open(WristbandSetupActivity.class, new Intent());
    int closed = stops(a).size();
    View head = find(stops(a), "İkinci ve üçüncü ağ");
    assertTrue(ScreenStops.speech(head), ScreenStops.speech(head).contains("Kapalı, açmak için dokun"));
    in.runOnMainSync(head::performClick);
    in.waitForIdleSync();
    assertTrue(ScreenStops.speech(head), ScreenStops.speech(head).contains("Açık, kapatmak için dokun"));
    assertEquals("two networks, a label and a field each", closed + 8, stops(a).size());
    assertNotNull("a field is known by its label", find(stops(a), "3. ağın parolası"));
    SystemClock.sleep(1200); // a second touch at once is taken for a trembling finger
    in.runOnMainSync(head::performClick);
    in.waitForIdleSync();
    assertEquals(closed, stops(a).size());
    in.runOnMainSync(a::finish);
  }

  private static java.lang.reflect.Field field(Object o, String name) throws ReflectiveOperationException {
    java.lang.reflect.Field f = o.getClass().getDeclaredField(name);
    f.setAccessible(true);
    return f;
  }

  private static void call(Object o, String name, Class<?>[] types, Object... args) throws ReflectiveOperationException {
    java.lang.reflect.Method m = o.getClass().getDeclaredMethod(name, types);
    m.setAccessible(true);
    m.invoke(o, args);
  }

  private interface Step {
    void run() throws Exception;
  }

  private void onMain(Step s) {
    in.runOnMainSync(() -> {
      try {
        s.run();
      } catch (Exception e) {
        throw new AssertionError(e);
      }
    });
    SystemClock.sleep(600);
  }

  /** Too many wrong tokens (services/ocr/token_guard.py): one sentence, nothing sent again by itself. */
  @Test
  public void tooManyTriesSayOnlyHowLongToWait() throws Exception {
    in.runOnMainSync(() -> SelfVoice.set(c, false));
    int[] sent = {0};
    HttpsClient.Transport t = (url, headers, body, ms) -> {
      sent[0]++;
      return new HttpsClient.Reply(
          429, "{\"ok\":false,\"error\":\"rate_limited\",\"retry_after\":3}".getBytes(java.nio.charset.StandardCharsets.UTF_8), "3");
    };
    String url = "https://rehber.example.org", token = "0123456789abcdef0123456789abcdef0123456789abcdef";
    String want = "Çok sık denendi. 3 saniye sonra yeniden dene.";
    ManageApi manage = new ManageApi(url, token, t);

    // The first connection, typed by hand.
    Activity a = open(AssistantActivity.class, new Intent());
    ManageApi.ApiException[] e = {null};
    try {
      manage.status();
    } catch (ManageApi.ApiException x) {
      e[0] = x;
    }
    assertEquals(ManageApi.Failure.RATE_LIMITED, e[0].failure);
    View connect = find(stops(a), "Bu telefondan yönet");
    onMain(() -> call(a, "notConnected",
        new Class<?>[] {ManageApi.class, String.class, String.class, ManageApi.ApiException.class}, manage, url, token, e[0]));
    assertEquals(want, ((TextView) field(a, "result").get(a)).getText().toString());
    assertNull("the token is not called wrong", ((EditText) field(a, "tokenField").get(a)).getError());
    assertFalse(connect.isEnabled());
    SystemClock.sleep(3_000);
    assertTrue(connect.isEnabled());

    // Connected before; the state is asked for.
    sent[0] = 0;
    onMain(() -> {
      field(a, "api").set(a, manage);
      call(a, "refreshAll", new Class<?>[] {boolean.class}, true);
    });
    assertEquals(want, ((TextView) field(a, "result").get(a)).getText().toString());
    SystemClock.sleep(3_500);
    assertEquals("sent again by itself", 1, sent[0]);
    in.runOnMainSync(a::finish);

    // A question to the assistant.
    sent[0] = 0;
    Activity p = open(PhoneAssistantActivity.class, new Intent());
    onMain(() -> {
      field(p, "api").set(p, new AgentApi(url, token, null, t));
      ((View) field(p, "connectBox").get(p)).setVisibility(View.GONE);
      call(p, "ask", new Class<?>[] {String.class}, "saat kaç");
    });
    assertEquals(want, ((TextView) field(p, "status").get(p)).getText().toString());
    assertEquals("not sent to the connection screen", View.GONE, ((View) field(p, "connectBox").get(p)).getVisibility());
    SystemClock.sleep(3_500);
    assertEquals("sent again by itself", 1, sent[0]);
    in.runOnMainSync(p::finish);
  }
}
