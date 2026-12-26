package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityManager;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/**
 * The emergency countdown as a full screen: opened by the countdown notification's full-screen
 * intent (screen off or locked, where Android allows it) or by tapping the notification. Shown over
 * the lock screen; "İptal" first, then "Şimdi gönder" and "112'yi ara" (dial only, the user
 * presses call). It shows the one countdown of {@link EmergencyCenter} and owns nothing: closing
 * this screen does not cancel, the notification stays until the countdown ends.
 */
@SuppressLint("SetTextI18n")
public final class EmergencyAlertActivity extends Activity implements EmergencyCenter.Display {
  private EmergencyCenter center;
  private Ui ui;
  private TextView title, message, remaining;
  private EmergencyPlan.Reason shown;
  private boolean visible;
  private Object backHandle;
  private long lastBackAt = -1L;

  @Override
  public void onCreate(Bundle state) {
    super.onCreate(state);
    if (Build.VERSION.SDK_INT >= 27) {
      setShowWhenLocked(true);
      setTurnScreenOn(true);
    } else {
      getWindow()
          .addFlags(
              WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED | WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON);
    }
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    setTitle("Acil yardım");
    SharedPreferences prefs = getSharedPreferences("rehber_prefs", MODE_PRIVATE);
    UserProfile profile = UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
    ui = new Ui(this, profile.highContrastLargeUi);
    ui.setTremorGuardMs(profile.tremorGuardMs);
    center = EmergencyCenter.get(this);

    LinearLayout box = ui.column();
    box.setBackgroundColor(ui.color(R.color.bg));
    title = ui.heading(HeadlessPolicy.alertTitle(center.reason()), 28);
    Ui.paneTitle(title, "Acil yardım");
    box.addView(title, ui.matchWrap(0));
    message = ui.text("", 20, R.color.text);
    message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_ASSERTIVE);
    box.addView(message, ui.matchWrap(16));
    remaining = ui.text("", 18, R.color.text_muted);
    box.addView(remaining, ui.matchWrap(8));
    ui.button(
        box,
        "İptal",
        R.drawable.ic_close,
        Ui.Style.DANGER,
        () -> {
          center.cancelByUser();
          finish();
        });
    ui.button(box, "Şimdi gönder", R.drawable.ic_warning, Ui.Style.PRIMARY, () -> center.sendNow());
    ui.button(box, "112'yi ara", R.drawable.ic_warning, Ui.Style.OUTLINE, this::dial);
    box.addView(
        ui.text(
            "112 yalnız tuşlanır, aramayı sen başlatırsın. Bu ekranı kapatmak geri sayımı durdurmaz;"
                + " durdurmak için İptal'e dokun.",
            15,
            R.color.text_muted),
        ui.matchWrap(10));
    // Edge to edge (always from Android 15, no opt-out from Android 16): a dark band under the
    // status bar keeps its icons readable, İptal and the rest stay clear of the bars and cutout.
    LinearLayout screen = ui.column();
    screen.setBackgroundColor(ui.color(R.color.bg));
    View scrim = new View(this);
    scrim.setBackgroundColor(ui.color(R.color.bar));
    screen.addView(scrim, new LinearLayout.LayoutParams(-1, 0));
    ScrollView scroll = new ScrollView(this);
    scroll.setFillViewport(true);
    scroll.addView(box);
    screen.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
    ui.onEdges(
        screen,
        e -> {
          scrim.getLayoutParams().height = e.top;
          scrim.requestLayout();
          box.setPadding(ui.dp(20) + e.left, ui.dp(24), ui.dp(20) + e.right, ui.dp(24) + e.bottom);
        });
    setContentView(screen);
    // Predictive back (default when targeting Android 16): onBackPressed is not called there.
    backHandle = Ui.holdBack(getWindow(), this::back);
    center.addDisplay(this);
    if (!center.isActive()) showIdle();
  }

  /** Back before Android 16's predictive back (or without it). */
  @Override
  @SuppressWarnings("deprecation")
  public void onBackPressed() {
    back();
  }

  /**
   * Back never cancels. During a countdown the first press keeps the screen and says how to stop
   * it, so an accidental back gesture does not hide İptal; a second press soon after closes the
   * screen as before (the countdown goes on in the notification).
   */
  private void back() {
    long now = SystemClock.elapsedRealtime();
    boolean close =
        HeadlessPolicy.backClosesAlert(center != null && center.isActive(), lastBackAt < 0 ? -1L : now - lastBackAt);
    if (close) {
      finish();
      return;
    }
    lastBackAt = now;
    message.setText(HeadlessPolicy.ALERT_BACK_HINT);
  }

  @Override
  protected void onResume() {
    super.onResume();
    visible = true;
  }

  @Override
  protected void onPause() {
    visible = false;
    super.onPause();
  }

  @Override
  protected void onDestroy() {
    Ui.releaseBack(getWindow(), backHandle);
    if (center != null) center.removeDisplay(this);
    super.onDestroy();
  }

  private void showIdle() {
    message.setText("Şu an acil geri sayım yok.");
    remaining.setText("");
  }

  private void dial() {
    try {
      startActivity(new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")));
    } catch (ActivityNotFoundException | SecurityException e) {
      message.setText("Arama ekranı açılamadı. 112'yi telefonun tuş takımından ara.");
    }
  }

  // ---- EmergencyCenter.Display ------------------------------------------------------------

  @Override
  public void countdown(EmergencyPlan.Reason reason, int secondsLeft) {
    if (message == null) return;
    // The live region speaks the full text once and again only when the reason changes (a fall
    // during an SOS countdown); the seconds go to a quiet line so TalkBack is not flooded.
    if (shown != reason) {
      shown = reason;
      title.setText(HeadlessPolicy.alertTitle(reason));
      message.setText(center.countdownText(secondsLeft, HeadlessPolicy.CancelHint.ALERT_SCREEN));
    }
    remaining.setText("Kalan süre: " + secondsLeft + " saniye.");
  }

  @Override
  public void countdownEnded() {
    finish();
  }

  @Override
  public boolean announce(String text) {
    // A closing screen is not read any more: text-to-speech says it instead.
    if (!visible || isFinishing() || !talkBack() || message == null) return false;
    message.setText(text);
    return true;
  }

  private boolean talkBack() {
    AccessibilityManager am = getSystemService(AccessibilityManager.class);
    return am != null && am.isEnabled() && am.isTouchExplorationEnabled();
  }
}
