package org.rehber.bileklik;

import android.app.Activity;
import android.app.Application;
import android.app.LocaleManager;
import android.content.Context;
import android.content.pm.ActivityInfo;
import android.os.Build;
import android.os.Bundle;
import android.os.LocaleList;

/**
 * What holds for every screen: the app's own voice (SelfVoice), the language, and whether the
 * screen may turn. Phones start in portrait, because a turning screen moves every control; who has
 * the phone fixed sideways or needs wide lines switches "Ekran dönsün" on (WCAG 2.2 SC 1.3.4).
 */
public final class RehberApp extends Application {
  private static final String TURNS = "screen_turns";

  @Override
  public void onCreate() {
    super.onCreate();
    speakTurkish();
    SelfVoice.watch(this);
    registerActivityLifecycleCallbacks(
        new ActivityLifecycleCallbacks() {
          @Override
          public void onActivityCreated(Activity a, Bundle b) {
            // The router of the shortcuts has no window to turn.
            if (screenTurns(a) && !(a instanceof QuickActionActivity)) orient(a);
          }

          @Override public void onActivityStarted(Activity a) {}
          @Override public void onActivityResumed(Activity a) {}
          @Override public void onActivityPaused(Activity a) {}
          @Override public void onActivityStopped(Activity a) {}
          @Override public void onActivitySaveInstanceState(Activity a, Bundle b) {}
          @Override public void onActivityDestroyed(Activity a) {}
        });
  }

  /**
   * Every text here is Turkish, whatever language the phone has: Android 13+ is told so, and from
   * Android 14 on a screen reader can ask a window for its language and pick its voice by it.
   */
  private void speakTurkish() {
    if (Build.VERSION.SDK_INT < 33) return;
    LocaleManager languages = getSystemService(LocaleManager.class);
    LocaleList turkish = LocaleList.forLanguageTags("tr");
    if (languages != null && !turkish.equals(languages.getApplicationLocales())) languages.setApplicationLocales(turkish);
  }

  static boolean screenTurns(Context c) {
    return c.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).getBoolean(TURNS, false);
  }

  static void setScreenTurns(Activity a, boolean turns) {
    a.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE).edit().putBoolean(TURNS, turns).apply();
    orient(a);
  }

  /** USER, not SENSOR: the phone's own rotation lock still counts. */
  private static void orient(Activity a) {
    a.setRequestedOrientation(
        screenTurns(a) ? ActivityInfo.SCREEN_ORIENTATION_USER : ActivityInfo.SCREEN_ORIENTATION_PORTRAIT);
  }
}
