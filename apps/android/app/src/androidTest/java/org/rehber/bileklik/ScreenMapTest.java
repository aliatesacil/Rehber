package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.graphics.Rect;
import android.os.SystemClock;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import android.widget.ScrollView;
import android.widget.TextView;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.Callable;
import org.junit.After;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * The main screen on a device the way a screen reader and a finger meet it: how many stops there
 * are, whether every one has a name and a size, whether the two bottom buttons stay in place, and
 * the app's own voice (SelfVoice) driven by real touches. Counts go to logcat (tag REHBERMAP).
 */
@RunWith(AndroidJUnit4.class)
public class ScreenMapTest {
  private final Instrumentation in = InstrumentationRegistry.getInstrumentation();
  private MainActivity a;
  private float dp;

  @Before
  public void open() {
    Context c = in.getTargetContext();
    in.runOnMainSync(() -> SelfVoice.set(c, false));
    a = (MainActivity) in.startActivitySync(new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    in.waitForIdleSync();
    SystemClock.sleep(400);
    dp = c.getResources().getDisplayMetrics().density;
  }

  @After
  public void close() {
    in.runOnMainSync(() -> SelfVoice.set(a, false));
    a.finish();
    in.waitForIdleSync();
  }

  private <T> T ui(Callable<T> work) {
    Object[] out = new Object[1];
    in.runOnMainSync(() -> {
      try {
        out[0] = work.call();
      } catch (Exception e) {
        throw new AssertionError(e);
      }
    });
    @SuppressWarnings("unchecked")
    T t = (T) out[0];
    return t;
  }

  private List<View> stops() {
    return ui(() -> ScreenStops.of(a.getWindow().getDecorView()));
  }

  private View find(String start) {
    List<View> all = stops();
    for (View v : all) if (ui(() -> ScreenStops.name(v)).equals(start)) return v;
    for (View v : all) if (ui(() -> ScreenStops.name(v)).startsWith(start) && v.isClickable()) return v;
    throw new AssertionError(start + " is not on the screen");
  }

  private void click(String start) {
    View v = find(start);
    in.runOnMainSync(v::performClick);
    in.waitForIdleSync();
    SystemClock.sleep(500);
  }

  private Rect place(View v) {
    Rect r = new Rect();
    ui(() -> v.getGlobalVisibleRect(r));
    return r;
  }

  @Test
  public void everyPageIsShortNamedAndTouchable() {
    Rect talk = place(find("Konuş")), stop = place(find("Durdur"));
    List<String> way = new ArrayList<>();
    for (AppMap.Page p : AppMap.Page.values()) {
      if (p.parent == AppMap.Page.ROUTE) click("Yol");
      if (p != AppMap.Page.HOME) click(p.title);
      Set<String> names = new HashSet<>();
      List<View> all = stops();
      int n = 0;
      for (View v : all) {
        String name = ui(() -> ScreenStops.name(v));
        n++;
        Log.i("REHBERMAP", p + " " + n + " " + (ScreenStops.isHeading(v) ? "# " : "") + ui(() -> ScreenStops.speech(v)));
        if (!v.isClickable() || v instanceof TextView && ((TextView) v).isTextSelectable()) continue;
        assertTrue(p + ": two controls are called " + name, names.add(name));
        assertTrue(p + ": " + name + " is " + v.getHeight() / dp + " dp high", v.getHeight() >= 48 * dp - 1);
        assertTrue(p + ": " + name + " is narrow", v.getWidth() >= 48 * dp - 1);
      }
      way.add(p + "=" + n);
      assertEquals("Konuş moved on " + p, talk, place(find("Konuş")));
      assertEquals("Durdur moved on " + p, stop, place(find("Durdur")));
      while (ui(() -> find0("Geri")) != null) click("Geri");
      assertNotNull("back on the home page", ui(() -> find0("Rehber")));
    }
    Log.i("REHBERMAP", "TOPLAM " + way);
  }

  private View find0(String name) {
    for (View v : ScreenStops.of(a.getWindow().getDecorView())) if (ScreenStops.name(v).equals(name)) return v;
    return null;
  }

  @Test
  public void theHomePageFitsWithoutScrolling() {
    fits();
    android.content.SharedPreferences prefs = a.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE);
    String before = prefs.getString("user_profile", null);
    prefs.edit().putString("user_profile", UserProfile.SENIOR.name()).commit();
    try {
      a.finish();
      open();
      fits();
    } finally {
      prefs.edit().putString("user_profile", before).commit();
    }
  }

  private void fits() {
    View row = find("Acil yardım");
    View p = (View) row.getParent();
    while (!(p instanceof ScrollView)) p = (View) p.getParent();
    final View scroll = p;
    assertFalse("the last row must be reachable by touch alone", ui(() -> scroll.canScrollVertically(1)));
    assertTrue(place(row).bottom <= place(find("Konuş")).top);
  }

  // ---- the app's own voice, with real touches ---------------------------------------------------

  private void send(int action, long down, float... xy) {
    MotionEvent e = event(action, down, SystemClock.uptimeMillis(), xy);
    in.sendPointerSync(e);
    e.recycle();
  }

  private static MotionEvent event(int action, long down, long at, float... xy) {
    int n = xy.length / 2;
    MotionEvent.PointerProperties[] pp = new MotionEvent.PointerProperties[n];
    MotionEvent.PointerCoords[] pc = new MotionEvent.PointerCoords[n];
    for (int i = 0; i < n; i++) {
      pp[i] = new MotionEvent.PointerProperties();
      pp[i].id = i;
      pp[i].toolType = MotionEvent.TOOL_TYPE_FINGER;
      pc[i] = new MotionEvent.PointerCoords();
      pc[i].x = xy[2 * i];
      pc[i].y = xy[2 * i + 1];
      pc[i].pressure = pc[i].size = 1;
    }
    return MotionEvent.obtain(
        down, at, action, n, pp, pc, 0, 0, 1, 1, 0, 0, android.view.InputDevice.SOURCE_TOUCHSCREEN, 0);
  }

  /** A tap whose times are its own, however long this machine takes to deliver it. */
  private void tap(float x, float y, long at) {
    for (int up = 0; up < 2; up++) {
      MotionEvent e = event(up == 0 ? MotionEvent.ACTION_DOWN : MotionEvent.ACTION_UP, at, at + 40 * up, x, y);
      assertTrue(in.getUiAutomation().injectInputEvent(e, false));
      e.recycle();
    }
  }

  private void rest(View v, long ms) {
    Rect r = place(v);
    long t = SystemClock.uptimeMillis();
    send(MotionEvent.ACTION_DOWN, t, r.centerX(), r.centerY());
    SystemClock.sleep(ms);
    send(MotionEvent.ACTION_UP, t, r.centerX(), r.centerY());
    in.waitForIdleSync();
  }

  private void doubleTap(float x, float y) {
    long t = SystemClock.uptimeMillis();
    tap(x, y, t);
    tap(x, y, t + 120);
    in.waitForIdleSync();
    SystemClock.sleep(500);
  }

  private void until(String what, Callable<Boolean> true_) {
    long end = SystemClock.uptimeMillis() + 10_000;
    while (!ui(true_)) {
      assertTrue(what + "; said last: " + SelfVoice.lastSpoken, SystemClock.uptimeMillis() < end);
      SystemClock.sleep(50);
    }
  }

  private void swipe(float x0, float x1, float y) {
    long t = SystemClock.uptimeMillis();
    send(MotionEvent.ACTION_DOWN, t, x0, y);
    for (int i = 1; i <= 4; i++) {
      SystemClock.sleep(12);
      send(MotionEvent.ACTION_MOVE, t, x0 + (x1 - x0) * i / 4, y);
    }
    send(MotionEvent.ACTION_UP, t, x1, y);
    in.waitForIdleSync();
    SystemClock.sleep(100);
  }

  private void holdTwoFingers() {
    float x = 300, y = 900;
    long t = SystemClock.uptimeMillis();
    send(MotionEvent.ACTION_DOWN, t, x, y);
    send(MotionEvent.ACTION_POINTER_DOWN | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT), t, x, y, x + 400, y);
    SystemClock.sleep(1700);
    send(MotionEvent.ACTION_POINTER_UP | (1 << MotionEvent.ACTION_POINTER_INDEX_SHIFT), t, x, y, x + 400, y);
    send(MotionEvent.ACTION_UP, t, x, y);
    in.waitForIdleSync();
    SystemClock.sleep(200);
  }

  @Test
  public void twoFingersTurnTheVoiceOnAndTheScreenIsUsedWithoutSight() {
    holdTwoFingers();
    assertEquals(SelfVoice.ON, SelfVoice.lastSpoken);
    assertNotNull("the hold pressed nothing", find("Acil yardım"));

    rest(find("Tanı"), 350);
    assertEquals("Tanı, Para, renk, barkod, ışık, sesler, düğme", SelfVoice.lastSpoken);
    assertNotNull("a resting finger opens nothing", find("Yol"));

    swipe(300, 800, 1200);
    assertTrue(SelfVoice.lastSpoken, SelfVoice.lastSpoken.startsWith("Asistana sor"));
    swipe(800, 300, 1200);
    assertTrue(SelfVoice.lastSpoken, SelfVoice.lastSpoken.startsWith("Tanı"));

    doubleTap(540, 1500); // anywhere: the item read last opens
    assertNotNull(find("Para tanı"));
    assertEquals("the new page names itself", "Tanı, başlık", SelfVoice.lastSpoken);

    // Down to the switch by swiping: every row is reached and says its state.
    for (int i = 0; i < 20 && !SelfVoice.lastSpoken.startsWith("Çevre"); i++) swipe(300, 800, 1200);
    assertTrue(SelfVoice.lastSpoken, SelfVoice.lastSpoken.endsWith("kapalı, anahtar"));

    rest(find("Geri"), 350);
    doubleTap(540, 1500);
    assertTrue("back lands on the row it left", SelfVoice.lastSpoken.startsWith("Tanı, Para"));

    holdTwoFingers();
    assertEquals(SelfVoice.OFF, SelfVoice.lastSpoken);
    assertFalse(SelfVoice.wanted(a));
  }

  @Test
  public void dialogsAreReadToo() {
    in.runOnMainSync(() -> SelfVoice.set(a, true));
    click("Ayarlar");
    View speed = find("Konuşma hızı");
    rest(speed, 350);
    assertEquals("Konuşma hızı, Normal, liste", SelfVoice.lastSpoken);
    float y = place(speed).exactCenterY();
    doubleTap(540, y);
    until("the list opens", () -> !a.hasWindowFocus() && SelfVoice.lastSpoken.startsWith("Konuşma hızı")
        && !SelfVoice.lastSpoken.endsWith("liste"));
    Set<String> heard = new HashSet<>();
    for (int i = 0; i < 6; i++) {
      swipe(300, 800, y);
      heard.add(SelfVoice.lastSpoken);
      if (SelfVoice.lastSpoken.startsWith("Hızlı")) break;
    }
    assertTrue(heard.toString(), heard.contains("Normal, seçili"));
    assertTrue(heard.toString(), heard.contains("Hızlı, seçili değil"));
    doubleTap(540, y);
    until("the list closes", () -> a.hasWindowFocus());
    assertEquals(2, a.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).getInt("speech_rate_idx", -1));
    a.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).edit().remove("speech_rate_idx").commit();
  }

  /** The app is busy between two taps: they are still one double tap, by the time the finger touched. */
  @Test
  public void aBusyPhoneStillFeelsADoubleTap() {
    in.runOnMainSync(() -> SelfVoice.set(a, true));
    rest(find("Ayarlar"), 350);
    assertTrue(SelfVoice.lastSpoken, SelfVoice.lastSpoken.startsWith("Ayarlar"));
    long t = SystemClock.uptimeMillis();
    tap(540, 1200, t);
    SystemClock.sleep(60);
    new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> SystemClock.sleep(900));
    SystemClock.sleep(60);
    tap(540, 1200, t + 140);
    until("the page opens", () -> find0("Konuşma hızı") != null || find0("Konuşma hızı, Normal") != null
        || SelfVoice.lastSpoken.equals("Ayarlar, başlık"));
  }
}
