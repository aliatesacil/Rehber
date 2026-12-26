package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.Application;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.speech.tts.TextToSpeech;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.accessibility.AccessibilityManager;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.AdapterView;
import android.widget.CompoundButton;
import android.widget.EditText;
import android.widget.ListView;
import android.widget.ScrollView;
import java.lang.ref.WeakReference;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Proxy;
import java.util.List;
import java.util.Locale;

/**
 * "Dokunduğumu söyle": the app reads its own screen for someone who cannot see it and has no screen
 * reader running, which is where most people who lose their sight late stand. The gestures are
 * TalkBack's (TouchReader); with TalkBack on this steps aside completely. Off by default; holding
 * two fingers still on any screen for a second and a half turns it on or off, so it can be found
 * without sight. It sits in front of the window's touch input, so every screen and dialog of the
 * app has it without code of its own. What it cannot do: read the system keyboard.
 */
final class SelfVoice {
  static final String PREF = "self_voice";
  static final String ON =
      "Dokunduğumu söyle açıldı. Parmağını ekranda gezdir, altındakini söylerim. Seçmek için ekranın"
          + " herhangi bir yerine iki kez dokun. Sağa kaydırınca sonraki, sola kaydırınca önceki"
          + " seçeneğe geçersin. Kapatmak için iki parmağını ekranda basılı tut.";
  static final String OFF = "Dokunduğumu söyle kapandı.";
  static final String SYSTEM_WINDOW =
      "Telefon izin soruyor. O pencereyi ben okuyamam. Görmüyorsan iki ses tuşunu birlikte üç saniye"
          + " basılı tut; çoğu telefonda TalkBack açılır ve pencereyi okur.";
  static final String INVITE =
      "Rehber'e hoş geldin. Ekranı görmüyorsan iki parmağını ekranda iki saniye basılı tut;"
          + " dokunduğun her şeyi söylerim. Tanıtım için ses açma tuşuna basıp uygulamayı tanıt de.";

  /** A screen with a voice of its own: it falls silent when the finger moves on. */
  interface Speaks {
    void quiet();
  }

  private static final Handler MAIN = new Handler(Looper.getMainLooper());
  private static boolean on;
  private static TextToSpeech voice;
  private static boolean voiceReady;
  private static boolean keepTalking;
  private static String waitingSpeech;
  private static WeakReference<Activity> front = new WeakReference<>(null);
  private static WeakReference<SelfVoice> frontWindow = new WeakReference<>(null);
  /** What was spoken last (device tests: the emulator image has no voice). */
  static String lastSpoken = "";

  private final Window window;
  private final Context context;
  private final Window.Callback inner;
  private final TouchReader reader;
  private final float density;
  private View current;
  /** The gesture that turned the voice on or off is not also a touch on the screen. */
  private boolean swallow;
  private final Marker marker = new Marker();
  private final Runnable clock = this::tick;

  private SelfVoice(Window window, Context context) {
    this.window = window;
    this.context = context;
    inner = window.getCallback();
    density = context.getResources().getDisplayMetrics().density;
    reader = new TouchReader(56, 14);
  }

  // ---- Attaching ------------------------------------------------------------------------------

  /** Every activity of the app; called once from RehberApp. */
  static void watch(Application app) {
    on = wanted(app);
    app.registerActivityLifecycleCallbacks(
        new Application.ActivityLifecycleCallbacks() {
          @Override
          public void onActivityResumed(Activity a) {
            front = new WeakReference<>(a);
            SelfVoice s = attach(a.getWindow(), a);
            frontWindow = new WeakReference<>(s);
            // The countdown of an emergency is being spoken there: nothing talks over it.
            if (active(a) && !(a instanceof EmergencyAlertActivity)) MAIN.postDelayed(() -> s.announceWindow(String.valueOf(a.getTitle())), 350);
          }

          @Override
          public void onActivityPaused(Activity a) {
            if (voice != null && !keepTalking) voice.stop();
            keepTalking = false;
          }

          @Override public void onActivityCreated(Activity a, Bundle b) {}
          @Override public void onActivityStarted(Activity a) {}
          @Override public void onActivityStopped(Activity a) {}
          @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
          @Override public void onActivityDestroyed(Activity a) {}
        });
  }

  /** Builds and shows a dialog that the app's own voice can read. */
  static AlertDialog show(AlertDialog.Builder builder) {
    return shown(builder.show(), true);
  }

  /** @param announce false where the screen itself speaks at once (an emergency) */
  static AlertDialog shown(AlertDialog dialog, boolean announce) {
    Window w = dialog.getWindow();
    if (w == null) return dialog;
    SelfVoice before = frontWindow.get();
    SelfVoice s = attach(w, dialog.getContext());
    frontWindow = new WeakReference<>(s);
    w.getDecorView()
        .addOnAttachStateChangeListener(
            new View.OnAttachStateChangeListener() {
              @Override public void onViewAttachedToWindow(View v) {}

              @Override
              public void onViewDetachedFromWindow(View v) {
                if (frontWindow.get() == s) frontWindow = new WeakReference<>(before);
              }
            });
    if (announce && active(dialog.getContext())) MAIN.postDelayed(() -> s.announceWindow(""), 350);
    return dialog;
  }

  private static SelfVoice attach(Window w, Context c) {
    Object tag = w.getDecorView().getTag(R.id.self_voice);
    if (tag instanceof SelfVoice) return (SelfVoice) tag;
    SelfVoice s = new SelfVoice(w, c);
    w.getDecorView().setTag(R.id.self_voice, s);
    // Window.Callback grows with each Android version: everything but touch is passed on as it is.
    w.setCallback(
        (Window.Callback)
            Proxy.newProxyInstance(
                SelfVoice.class.getClassLoader(),
                new Class<?>[] {Window.Callback.class},
                (proxy, method, args) -> {
                  if ("dispatchTouchEvent".equals(method.getName()) && s.touch((MotionEvent) args[0])) return true;
                  try {
                    return method.invoke(s.inner, args);
                  } catch (InvocationTargetException e) {
                    throw e.getCause() == null ? e : e.getCause();
                  }
                }));
    return s;
  }

  // ---- State ----------------------------------------------------------------------------------

  static boolean wanted(Context c) {
    return c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).getBoolean(PREF, false);
  }

  private static boolean screenReader(Context c) {
    AccessibilityManager am = c.getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }

  /** On, and no real screen reader is running. */
  static boolean active(Context c) {
    return on && !screenReader(c);
  }

  static void set(Context c, boolean enabled) {
    on = enabled;
    c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).edit().putBoolean(PREF, enabled).apply();
    SelfVoice s = frontWindow.get();
    if (!enabled && s != null) s.mark(null);
    Activity a = front.get();
    if (a instanceof MainActivity) ((MainActivity) a).selfVoiceChanged();
    Runnable heard = Ears.close(SystemClock.elapsedRealtime()); // this has to be heard
    speak(c, Ears.speaking(enabled ? ON : OFF));
    if (heard != null) heard.run();
  }

  /** Asks Android for a permission; its window belongs to the system, so what to do is said first. */
  static void ask(Activity a, String[] permissions, int request) {
    if (active(a)) {
      speak(a, SYSTEM_WINDOW);
      keepTalking = true;
    }
    a.requestPermissions(permissions, request);
  }

  /** A result on a screen without a voice of its own (TalkBack hears the live region). */
  static void tell(Context c, CharSequence text) {
    if (active(c)) speak(c, text.toString());
  }

  /** A page came up inside a screen: the reading position moves there. */
  static void focus(View v) {
    SelfVoice s = frontWindow.get();
    if (s != null && active(v.getContext()) && v.getRootView() == s.window.getDecorView()) s.read(v, "");
  }

  // ---- Touch ----------------------------------------------------------------------------------

  private boolean touch(MotionEvent e) {
    if (screenReader(context)) return false;
    boolean was = on;
    float x = e.getX(0) / density, y = e.getY(0) / density;
    // When the finger moved, not when this busy thread got to it: a double tap stays one.
    long now = e.getEventTime();
    TouchReader.Act act = null;
    switch (e.getActionMasked()) {
      case MotionEvent.ACTION_DOWN:
        swallow = false;
        act = reader.down(x, y, now);
        break;
      case MotionEvent.ACTION_POINTER_DOWN:
        if (e.getPointerCount() == 2) act = reader.pointerDown(e.getX(1) / density, e.getY(1) / density, now);
        else reader.cancel();
        break;
      case MotionEvent.ACTION_MOVE:
        act =
            e.getPointerCount() == 2
                ? reader.moveTwo((e.getX(0) + e.getX(1)) / 2 / density, (e.getY(0) + e.getY(1)) / 2 / density, now)
                : reader.move(x, y, now);
        break;
      case MotionEvent.ACTION_UP:
        act = reader.up(x, y, now);
        break;
      case MotionEvent.ACTION_CANCEL:
        reader.cancel();
        break;
      default:
        break;
    }
    MAIN.removeCallbacks(clock);
    if (reader.waiting()) MAIN.postDelayed(clock, 40);
    if (swallow) return true;
    if (!was) return false; // only the two-finger hold is listened for (tick)
    if (act != null) perform(act);
    return true;
  }

  private void tick() {
    TouchReader.Act act = reader.tick(SystemClock.uptimeMillis());
    if (act != null && act.kind == TouchReader.Kind.TOGGLE) {
      swallow = true;
      if (!on) {
        // The fingers may rest on a button: it must not be pressed by letting go.
        long t = SystemClock.uptimeMillis();
        MotionEvent cancel = MotionEvent.obtain(t, t, MotionEvent.ACTION_CANCEL, 0, 0, 0);
        inner.dispatchTouchEvent(cancel);
        cancel.recycle();
      }
      window.getDecorView().performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
      set(context, !on);
    } else if (act != null && on) perform(act);
    if (reader.waiting()) MAIN.postDelayed(clock, 40);
  }

  private void perform(TouchReader.Act act) {
    switch (act.kind) {
      case EXPLORE:
        explore(act.x * density, act.y * density);
        break;
      case NEXT:
        step(1, false);
        break;
      case PREVIOUS:
        step(-1, false);
        break;
      case NEXT_HEADING:
        step(1, true);
        break;
      case PREVIOUS_HEADING:
        step(-1, true);
        break;
      case ACTIVATE:
        activate();
        break;
      case SCROLL:
        scroll(Math.round(act.y * density));
        break;
      case HUSH:
        hush();
        if (voice != null) voice.stop();
        break;
      default:
        break;
    }
  }

  private void explore(float x, float y) {
    View hit = null;
    Rect r = new Rect();
    for (View v : ScreenStops.of(window.getDecorView()))
      if (v.getGlobalVisibleRect(r) && r.contains(Math.round(x), Math.round(y))) hit = v;
    if (hit != null && hit != current) read(hit, "");
    else if (hit != null && !lastSpoken.startsWith(ScreenStops.name(hit))) read(hit, "");
  }

  private void step(int by, boolean headings) {
    List<View> all = ScreenStops.of(window.getDecorView());
    if (all.isEmpty()) return;
    int at = all.indexOf(current);
    int i = at < 0 ? (by > 0 ? 0 : all.size() - 1) : at + by;
    while (headings && i >= 0 && i < all.size() && !ScreenStops.isHeading(all.get(i))) i += by;
    if (i < 0 || i >= all.size()) {
      window.getDecorView().performHapticFeedback(HapticFeedbackConstants.LONG_PRESS);
      say(headings ? "Başka başlık yok." : by > 0 ? "Ekranın sonu." : "Ekranın başı.");
      return;
    }
    read(all.get(i), "");
  }

  private void read(View v, String before) {
    current = v;
    ViewGroup p = scroller(v);
    if (p instanceof ScrollView) Ui.scrollIntoView((ScrollView) p, v);
    v.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
    mark(v);
    say(before + ScreenStops.speech(v));
  }

  @SuppressLint("ClickableViewAccessibility")
  private void activate() {
    View v = current;
    if (v == null || !v.isAttachedToWindow() || !v.isShown()) {
      say("Önce parmağını gezdirip bir seçenek bul.");
      return;
    }
    if (!v.isEnabled()) {
      say(ScreenStops.speech(v));
      return;
    }
    if (voice != null) voice.stop();
    if (v instanceof EditText) {
      v.requestFocus();
      InputMethodManager im = context.getSystemService(InputMethodManager.class);
      if (im != null) im.showSoftInput(v, 0);
      say("Yazı alanı açıldı. Klavyenin mikrofonuyla söyleyebilirsin.");
      return;
    }
    if (v.getParent() instanceof AdapterView) {
      AdapterView<?> list = (AdapterView<?>) v.getParent();
      int pos = list.getPositionForView(v);
      if (pos == AdapterView.INVALID_POSITION) return;
      list.performItemClick(v, pos, list.getItemIdAtPosition(pos));
      // A ticked row has no voice of its own.
      MAIN.postDelayed(
          () -> {
            AccessibilityNodeInfo n = v.isShown() ? v.createAccessibilityNodeInfo() : null;
            if (n != null && n.isCheckable() && current == v) say(ScreenStops.speech(v));
          },
          200);
      return;
    }
    if (!v.performClick()) say(ScreenStops.speech(v));
    // A tick box or a folded group has no voice of its own; the rows of the main screen do.
    else if (v instanceof CompoundButton || v.getTag(R.id.fold_head) != null)
      MAIN.postDelayed(
          () -> {
            if (v.isShown() && current == v) say(ScreenStops.speech(v));
          },
          200);
  }

  private static ViewGroup scroller(View v) {
    for (Object p = v.getParent(); p instanceof View; p = ((View) p).getParent())
      if (p instanceof ScrollView || p instanceof ListView) return (ViewGroup) p;
    return null;
  }

  private void scroll(int dy) {
    View from = current != null && current.isShown() ? current : null;
    ViewGroup target = from == null ? null : scroller(from);
    if (target == null || !(target.canScrollVertically(1) || target.canScrollVertically(-1)))
      target = biggestScroller(window.getDecorView());
    if (target instanceof ListView) ((ListView) target).scrollListBy(dy);
    else if (target != null) target.scrollBy(0, dy);
    mark(current);
  }

  private static ViewGroup biggestScroller(View v) {
    if (!v.isShown() || !(v instanceof ViewGroup)) return null;
    if ((v instanceof ScrollView || v instanceof ListView)
        && (v.canScrollVertically(1) || v.canScrollVertically(-1))) return (ViewGroup) v;
    ViewGroup best = null;
    for (int i = 0; i < ((ViewGroup) v).getChildCount(); i++) {
      ViewGroup g = biggestScroller(((ViewGroup) v).getChildAt(i));
      if (g != null && (best == null || g.getHeight() > best.getHeight())) best = g;
    }
    return best;
  }

  /** A screen or dialog came up: its name, then what comes first in it. */
  private void announceWindow(String title) {
    if (!window.getDecorView().isShown() || frontWindow.get() != this || !active(context)) return;
    List<View> all = ScreenStops.of(window.getDecorView());
    if (all.isEmpty()) return;
    View first = all.get(0);
    for (View v : all)
      if (ScreenStops.isHeading(v)) {
        first = v;
        break;
      }
    boolean named = title.isEmpty() || title.equals("null") || ScreenStops.name(first).startsWith(title);
    read(first, named ? "" : title + ". ");
  }

  // ---- Voice and mark -------------------------------------------------------------------------

  private static void hush() {
    Activity a = front.get();
    if (a instanceof Speaks) ((Speaks) a).quiet();
  }

  private void say(String text) {
    speak(context, text);
  }

  /** Someone begins to speak to the phone. */
  static void silence() {
    waitingSpeech = null;
    if (voice != null) voice.stop();
  }

  private static void speak(Context c, String text) {
    // The name of a row under the finger ("Durdur", "Acil yardım") would be heard as a command.
    if (Ears.listening()) return;
    lastSpoken = text;
    hush();
    if (voice == null) {
      waitingSpeech = text;
      Context app = c.getApplicationContext();
      voice =
          new TextToSpeech(
              app,
              result -> {
                if (result != TextToSpeech.SUCCESS || voice == null) return;
                int lang = voice.setLanguage(new Locale("tr", "TR"));
                voiceReady = lang != TextToSpeech.LANG_MISSING_DATA && lang != TextToSpeech.LANG_NOT_SUPPORTED;
                if (waitingSpeech != null && !Ears.listening()) utter(app, waitingSpeech);
                waitingSpeech = null;
              });
    } else if (!voiceReady) waitingSpeech = text;
    else utter(c, text);
  }

  private static void utter(Context c, String text) {
    if (!voiceReady) return;
    int rate = c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).getInt("speech_rate_idx", 1);
    // A little quicker than reading aloud: names of buttons are heard many times.
    voice.setSpeechRate(new float[] {1.0f, 1.2f, 1.5f, 1.9f}[Math.max(0, Math.min(3, rate))]);
    voice.speak(TrSpeechNormalizer.forTts(text), TextToSpeech.QUEUE_FLUSH, null, "self");
  }

  private void mark(View v) {
    View decor = window.getDecorView();
    decor.getOverlay().remove(marker);
    if (v == null || !v.isShown()) return;
    decor.post(
        () -> {
          Rect r = new Rect();
          if (current != v || !v.getGlobalVisibleRect(r)) return;
          marker.setBounds(r);
          marker.width = 5 * density;
          decor.getOverlay().remove(marker);
          decor.getOverlay().add(marker);
        });
  }

  /** A thick two-tone frame, seen on black and on white: for the sight that is left. */
  private static final class Marker extends Drawable {
    float width = 10;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);

    @Override
    public void draw(Canvas c) {
      Rect b = getBounds();
      paint.setStyle(Paint.Style.STROKE);
      paint.setStrokeWidth(width * 1.8f);
      paint.setColor(0xFF000000);
      float h = width;
      c.drawRoundRect(b.left + h, b.top + h, b.right - h, b.bottom - h, 24, 24, paint);
      paint.setStrokeWidth(width);
      paint.setColor(0xFFFFD400);
      c.drawRoundRect(b.left + h, b.top + h, b.right - h, b.bottom - h, 24, 24, paint);
    }

    @Override public void setAlpha(int alpha) {}
    @Override public void setColorFilter(ColorFilter f) {}
    @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
  }
}
