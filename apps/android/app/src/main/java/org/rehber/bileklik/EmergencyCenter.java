package org.rehber.bileklik;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.app.ActivityManager;
import android.app.KeyguardManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ActivityNotFoundException;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.drawable.Icon;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.media.AudioAttributes;
import android.net.Uri;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.provider.Settings;
import android.speech.tts.TextToSpeech;
import android.telephony.SmsManager;
import android.telephony.TelephonyManager;
import android.view.accessibility.AccessibilityManager;
import androidx.core.content.ContextCompat;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * The emergency flow of this process, independent of any screen: the countdown after a wristband
 * SOS or confirmed fall (or the SOS button), the SMS to the user's emergency contacts, the
 * share-sheet fallback and the "112'yi ara" dial action (dial only: the call is never placed by
 * the app). Decisions are in {@link EmergencyFlow}, {@link EmergencyPlan} and {@link
 * HeadlessPolicy}; this class only executes them.
 *
 * <p>Band events come once per packet from {@link LinkHub} ({@link LinkHub.SafetySink}), so the
 * main screen and {@link RehberLinkService} can both listen without a second countdown or a second
 * SMS. The main screen attaches as the {@link Host} and shows the countdown dialog, the
 * child/senior confirmation, the SMS permission prompt and the share sheet. Off screen (in the
 * background, or with the app swiped away while the service keeps running) the countdown is a
 * high-priority notification with an "İptal" action and a full-screen {@link
 * EmergencyAlertActivity} where Android allows it, and it is spoken with text-to-speech, which
 * TalkBack users hear as well.
 *
 * <p>No new network destination: SMS only to the stored contacts ({@link EmergencyContactStore}).
 * Main thread only; one instance per process.
 */
final class EmergencyCenter implements LinkHub.SafetySink {
  /** Something that shows the countdown: the main screen's dialog or the alert screen. */
  interface Display {
    /** Shows or refreshes the countdown; {@code reason} picks the title. */
    void countdown(EmergencyPlan.Reason reason, int secondsLeft);

    /** The countdown is over (sent or cancelled). */
    void countdownEnded();

    /**
     * Announces urgent text through this screen (a live region while it is in front and TalkBack
     * runs); false when it cannot, then text-to-speech says it.
     */
    boolean announce(String text);
  }

  /** The main screen while it exists. */
  interface Host extends Display {
    /** Resumed and in front. */
    boolean visible();

    /** The screen's own speech path (live region, TTS, quiet mode rules); ends the listening first. */
    void sayUrgent(String text);

    /** Someone begins to speak to the phone: not another word from here. */
    void quiet();

    /** Once a second during the countdown (vibration with the user's profile). */
    void countdownTick();

    /** Child/senior manual SOS: asks, then runs {@code yes}; false when no dialog can open. */
    boolean confirm(String message, Runnable yes);

    /** A call for help in doubt, heard by a screen that is going away: asked here, aloud. */
    void ask(VoiceTurn.Act act);

    /** Manual SOS without SMS permission while the user holds the phone: ask once. */
    void requestSmsPermission(EmergencyPlan.Reason reason, String message);

    /** Starts a screen (the share sheet) from the activity; false when no app can take it. */
    boolean startUi(Intent intent);

    /** The freshest position the screen knows (phone navigation, route recording), or null. */
    EmergencyPlan.Fix fix();
  }

  static final String SOS_CHANNEL_ID = "rehber_emergency";
  /** The failure alert (message could not go out off screen). */
  static final int SOS_NOTIFICATION_ID = 112;
  /** The countdown alert with the "İptal" action. */
  static final int COUNTDOWN_NOTIFICATION_ID = 111;
  private static final String ACTION_SOS_SENT = "org.rehber.bileklik.SOS_SMS_SENT";
  private static final long REPORT_TIMEOUT_MS = 30_000L;
  /** A little longer than the last of {@link BleLink#CALL_ANSWERS_MS}. */
  static final long CALL_ANSWERED_MS = 3_000L;
  private static final String CANCELLED = "Acil mesaj iptal edildi.";

  /** Holds only the application context (see {@link #get}), like {@link LinkHub}. */
  @SuppressLint("StaticFieldLeak")
  private static EmergencyCenter instance;

  private final Context app;
  private final Handler handler = new Handler(Looper.getMainLooper());
  private final EmergencyContactStore contacts;
  private final EmergencyFlow flow;
  private final EmergencyFlow.EventFilter events = new EmergencyFlow.EventFilter();
  /** What the wristband hears about its call; written by {@link BleLink}, also by the next one. */
  final WristCall wrist = new WristCall();
  private final List<Display> displays = new ArrayList<>();
  private Host host;
  /** The screen's last position, kept when it goes away (with the time it was taken). */
  private EmergencyPlan.Fix hostFix;
  private long hostFixAt;
  private EmergencyPlan.Fix sosFix;
  private LocationListener sosLocationListener;
  private EmergencyPlan.Delivery delivery;
  /** The same after {@link #REPORT_TIMEOUT_MS}: a report that comes late is still news for the wristband. */
  private EmergencyPlan.Delivery late;
  private BroadcastReceiver smsSentReceiver;
  private int batch = 0;
  private EmergencyPlan.Reason lastReason = EmergencyPlan.Reason.MANUAL_SOS;
  private String lastMessage = "";
  private boolean countdownNotified;
  private TextToSpeech tts;
  private boolean ttsReady, ttsInitFailed;
  private String pendingSpeech;
  /** Keeps the CPU awake from the countdown's start until the SMS result (screen off, no link). */
  private PowerManager.WakeLock alertLock;
  private final List<Runnable> idleWaiters = new ArrayList<>();

  private final Runnable tick =
      new Runnable() {
        @Override
        public void run() {
          long now = SystemClock.elapsedRealtime();
          switch (flow.tick(now)) {
            case IDLE:
              return;
            case DUE:
              dispatch();
              return;
            default:
              int left = flow.secondsLeft(now);
              for (Display d : snapshot()) d.countdown(flow.reason(), left);
              if (!countdownNotified && HeadlessPolicy.countdownNotification(countdownOnScreen()))
                postCountdownNotification(left);
              Host h = host;
              if (h != null) h.countdownTick();
              else vibrate(60L);
              handler.postDelayed(this, 1000);
          }
        }
      };
  private final Runnable reportTimeout = () -> reportDelivery(true);

  static EmergencyCenter get(Context context) {
    if (instance == null) instance = new EmergencyCenter(context.getApplicationContext());
    return instance;
  }

  private EmergencyCenter(Context app) {
    this.app = app;
    contacts = new EmergencyContactStore(app);
    flow = new EmergencyFlow(contacts.loadGate(bootId(), SystemClock.elapsedRealtime()));
    LinkHub.get(app).setSafetySink(this);
  }

  // ---- Screens -----------------------------------------------------------------------------

  /** The main screen is there: it shows a countdown already running (e.g. after rotation). */
  void attachHost(Host h) {
    host = h;
    addDisplay(h);
  }

  /**
   * The main screen goes away. {@code keepCountdown} ({@link
   * HeadlessPolicy#keepCountdownWithoutScreen}): a running countdown continues off screen;
   * otherwise it is cancelled silently, as before.
   */
  void detachHost(Host h, boolean keepCountdown) {
    if (host == h) {
      EmergencyPlan.Fix f = h.fix();
      if (f != null && f.isValid()) {
        hostFix = f;
        hostFixAt = SystemClock.elapsedRealtime();
      }
      host = null;
    }
    displays.remove(h);
    if (!flow.isActive()) return;
    if (!keepCountdown) {
      // Nobody has decided that: the wristband goes on with its own ways to call and hears that this one has failed.
      wrist.handedOut(SystemClock.elapsedRealtime());
      cancel();
      settled(false);
      return;
    }
    // Off screen now (swiped away): the notification and alert carry it. A rotation keeps the app
    // in front, so nothing is posted; the tick posts it later if the app leaves the screen.
    if (!countdownNotified && HeadlessPolicy.countdownNotification(appOnScreen()))
      postCountdownNotification(flow.secondsLeft(SystemClock.elapsedRealtime()));
  }

  void addDisplay(Display d) {
    if (d == null) return;
    if (!displays.contains(d)) displays.add(d);
    if (flow.isActive()) d.countdown(flow.reason(), flow.secondsLeft(SystemClock.elapsedRealtime()));
  }

  void removeDisplay(Display d) {
    displays.remove(d);
  }

  private List<Display> snapshot() {
    return new ArrayList<>(displays);
  }

  boolean isActive() {
    return flow.isActive();
  }

  EmergencyPlan.Reason reason() {
    return flow.reason();
  }

  int secondsLeft() {
    return flow.secondsLeft(SystemClock.elapsedRealtime());
  }

  /** The countdown text for a screen: the main screen also takes the voice command. */
  String countdownText(int secondsLeft, HeadlessPolicy.CancelHint hint) {
    int n = contacts.load().size();
    EmergencyPlan.Channel channel = EmergencyPlan.channel(n, has(Manifest.permission.SEND_SMS), canSendSms());
    return HeadlessPolicy.countdownSpeech(secondsLeft, channel, n, flow.reason(), hint);
  }

  // ---- Band events -------------------------------------------------------------------------

  @Override
  public void safetyEvent(byte[] p, long msSincePhoneStop) {
    if (p == null || p.length < 3) return;
    int id = p[1] & 255;
    // With the screen dark too the wristband gets its answers (BleLink.CALL_ANSWERS_MS).
    if (EmergencyFlow.startsEmergency(id)) stayAwake(CALL_ANSWERED_MS);
    long now = SystemClock.elapsedRealtime();
    if (!events.accept(id, p[2] & 255, now)) {
      if (EmergencyFlow.startsEmergency(id)) {
        wrist.repeated(now);
        LinkHub.get(app).sendCallResult();
      }
      return;
    }
    EmergencyPlan.Reason reason = EmergencyFlow.reasonFor(id);
    if (reason != null) {
      // Acted on whether the app is on screen, in the background or swiped away.
      Host h = host;
      if (h == null) vibrate(250L);
      start(reason);
      return;
    }
    // FALL_CANCELLED, or the wearer's physical STOP: after FALL_CONFIRMED the bracelet reports a
    // STOP press only as STOPPED. A STOPPED that merely echoes the phone's own STOP/STOP_ALL must
    // not cancel a fall alert (EmergencyPlan.braceletEventCancels).
    if (EmergencyPlan.braceletEventCancels(id, msSincePhoneStop) && cancel()) sayUrgent(CANCELLED);
  }

  // ---- Countdown ---------------------------------------------------------------------------

  /** Entry point for the SOS button / voice command and the band's SOS / confirmed fall. */
  void start(EmergencyPlan.Reason reason) {
    start(reason, false);
  }

  /** {@code confirmed}: the person has just said yes to a question, so no second one follows. */
  void start(EmergencyPlan.Reason reason, boolean confirmed) {
    // Before anything begins: "dur" from before the alarm must not end it, a call from before it is one.
    Runnable heard = Ears.close(SystemClock.elapsedRealtime());
    if (heard != null) heard.run();
    long now = SystemClock.elapsedRealtime();
    Host h = host;
    UserProfile profile = profile();
    EmergencyFlow.Start s = flow.start(reason, profile, now, h != null && h.visible() && !confirmed);
    boolean fromTheWrist = reason != EmergencyPlan.Reason.MANUAL_SOS;
    if (fromTheWrist && s != EmergencyFlow.Start.DUPLICATE) wrist.called(now);
    switch (s) {
      case UPGRADED:
        // A fall during a manual countdown upgrades the message; it never restarts the wait.
        sayUrgent(countdownText(flow.secondsLeft(now), hint()));
        refreshDisplays();
        if (countdownNotified) postCountdownNotification(flow.secondsLeft(now));
        return;
      case ALREADY_RUNNING:
        return;
      case DUPLICATE:
        if (fromTheWrist) wrist.merged(delivery != null, now);
        LinkHub.get(app).sendCallResult();
        sayUrgent(EmergencyPlan.Gate.speech(EmergencyPlan.Decision.DUPLICATE));
        return;
      case RATE_LIMITED:
        wrist.handedOut(now);
        if (appOnScreen()) sayUrgent(EmergencyPlan.Gate.speech(EmergencyPlan.Decision.RATE_LIMITED));
        escalateToShare(reason, composeMessage(reason), false, EmergencyPlan.backgroundRateLimitedSpeech());
        return;
      case CONFIRM:
        String msg =
            contacts.load().isEmpty()
                ? "Acil konum paylaşımı başlatılsın mı?"
                : "Acil kişilere konumunla SMS gönderilsin mi?";
        if (h != null && h.confirm(msg, () -> begin(reason, true))) return;
        begin(reason, false);
        return;
      case BEGIN:
      default:
        begin(reason, confirmed);
    }
  }

  private void begin(EmergencyPlan.Reason reason, boolean confirmed) {
    long now = SystemClock.elapsedRealtime();
    int seconds = EmergencyPlan.countdownSeconds(profile(), reason, confirmed);
    // "Time to take action" (Accessibility settings): after a confirmed fall, a user who needs
    // longer gets longer to cancel. A deliberate SOS keeps its seconds (EmergencyPlan).
    AccessibilityManager am = app.getSystemService(AccessibilityManager.class);
    if (am != null && Build.VERSION.SDK_INT >= 29 && seconds > 0)
      seconds =
          EmergencyPlan.accessibleCountdown(
              reason,
              seconds,
              am.getRecommendedTimeoutMillis(
                  seconds * 1000,
                  AccessibilityManager.FLAG_CONTENT_CONTROLS | AccessibilityManager.FLAG_CONTENT_TEXT));
    if (!flow.begin(reason, seconds, now)) return; // one countdown at a time
    holdAwake(HeadlessPolicy.alertWakeMs(seconds, REPORT_TIMEOUT_MS));
    countdownNotified = false;
    sosFix = currentFix();
    startSosLocationUpdates();
    sayUrgent(countdownText(seconds, hint()));
    if (seconds <= 0) {
      dispatch();
      return;
    }
    refreshDisplays();
    if (HeadlessPolicy.countdownNotification(countdownOnScreen())) postCountdownNotification(seconds);
    handler.removeCallbacks(tick);
    handler.postDelayed(tick, 1000);
  }

  /** "Acil yardım mı istiyorsun?" by the main screen, also while it is dark; false without one. */
  boolean ask(VoiceTurn.Act act) {
    Host h = host;
    if (h == null) return false;
    h.ask(act);
    return true;
  }

  /** For a question that is said again while the screen is dark. */
  void stayAwake(long ms) {
    if (!busy()) holdAwake(ms);
  }

  /** The dialog with İptal can be seen and touched: not behind the camera or another screen of the app. */
  private boolean countdownOnScreen() {
    Host h = host;
    return h != null && h.visible() && appOnScreen();
  }

  /** Where the spoken countdown tells the person to cancel. */
  private HeadlessPolicy.CancelHint hint() {
    return countdownOnScreen()
        ? HeadlessPolicy.CancelHint.SCREEN_AND_VOICE
        : HeadlessPolicy.CancelHint.NOTIFICATION;
  }

  private void refreshDisplays() {
    int left = flow.secondsLeft(SystemClock.elapsedRealtime());
    for (Display d : snapshot()) d.countdown(flow.reason(), left);
  }

  /** Stops a running countdown; true when there was one to stop. */
  boolean cancel() {
    boolean cancelled = flow.cancel();
    handler.removeCallbacks(tick);
    if (cancelled) {
      // Whoever did it: the wristband has said that the phone has its call.
      wrist.cancelled();
      LinkHub.get(app).sendCallResult();
      endCountdownUi();
      stopSosLocationUpdates();
      emergencyOver();
    }
    return cancelled;
  }

  /**
   * The countdown began with the first words of a sentence that says in the end that all is well: it ends without a
   * word, the question follows. False when there is nothing to take back: called off already, sent, begun by the
   * wristband, or asked for a second time since, for example with its SOS keys.
   */
  boolean takeBack() {
    return flow.askedOnce() && cancel();
  }

  /** See {@link EmergencyFlow#request}. */
  int request() {
    return flow.request();
  }

  /** "İptal" in the notification or on the alert screen: cancels and says so. */
  void cancelByUser() {
    if (cancel()) sayUrgent(CANCELLED);
    else cancelNotification(COUNTDOWN_NOTIFICATION_ID); // stale (e.g. the process was restarted)
  }

  /** "Hayır", "annem geldi gerek yok" while the countdown runs; true when that stopped it. */
  boolean cancelByRefusal(String said) {
    if (!isActive() || !EmergencyWords.calledBack(said)) return false;
    cancelByUser();
    return true;
  }

  /**
   * "İptal" was heard, but the sentence is not over: the message waits for it, long enough for the
   * sentence to be decided, but only once ({@link EmergencyPlan.Session#hold}).
   */
  void holdFor(VoiceTurn voice) {
    if (voice.stopping()) flow.hold(SystemClock.elapsedRealtime(), VoiceTurn.DECIDED_MS);
  }

  /** "Şimdi gönder". */
  void sendNow() {
    flow.sendNow(SystemClock.elapsedRealtime());
    dispatch();
  }

  private void endCountdownUi() {
    for (Display d : snapshot()) d.countdownEnded();
    cancelNotification(COUNTDOWN_NOTIFICATION_ID);
    countdownNotified = false;
  }

  private void dispatch() {
    EmergencyPlan.Reason reason = flow.claimDispatch();
    if (reason == null) return; // already sent or cancelled: never a second SMS
    wrist.handedOut(SystemClock.elapsedRealtime());
    handler.removeCallbacks(tick);
    endCountdownUi();
    // The gate records a send only when SMS starts (kept if a part succeeds) or the share sheet
    // really opens, so a failed attempt never blocks a retry.
    String message = composeMessage(reason);
    stopSosLocationUpdates();
    lastMessage = message;
    lastReason = reason;
    List<String> list = contacts.load();
    boolean permission = has(Manifest.permission.SEND_SMS);
    boolean telephony = canSendSms();
    if (EmergencyPlan.channel(list.size(), permission, telephony) == EmergencyPlan.Channel.SMS) {
      sendSms(reason, list, message);
      return;
    }
    Host h = host;
    if (!list.isEmpty() && telephony && !permission
        && reason == EmergencyPlan.Reason.MANUAL_SOS && h != null && h.visible()) {
      // The user is conscious and holding the phone: ask once, then send or fall back.
      sayUrgent("SMS izni gerekiyor. İzin verirsen mesaj hemen gönderilir.");
      h.requestSmsPermission(reason, message);
      emergencyOver(); // the visible screen carries it on from the permission answer
      return;
    }
    if (appOnScreen()) sayUrgent(EmergencyPlan.fallbackSpeech(list.size(), permission, telephony));
    escalateToShare(reason, message, true, null);
    emergencyOver();
  }

  // ---- Message -----------------------------------------------------------------------------

  private String composeMessage(EmergencyPlan.Reason reason) {
    EmergencyPlan.Fix fix = EmergencyPlan.Fix.better(sosFix, currentFix());
    LocalTime now = LocalTime.now();
    return EmergencyPlan.compose(reason, fix, phoneBatteryPercent(), now.getHour(), now.getMinute());
  }

  int phoneBatteryPercent() {
    BatteryManager bm = app.getSystemService(BatteryManager.class);
    int pct = bm == null ? -1 : bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
    return pct < 0 || pct > 100 ? -1 : pct;
  }

  private static EmergencyPlan.Fix fixFrom(Location l) {
    long age = (SystemClock.elapsedRealtimeNanos() - l.getElapsedRealtimeNanos()) / 1_000_000L;
    return new EmergencyPlan.Fix(
        l.getLatitude(), l.getLongitude(), l.hasAccuracy() ? l.getAccuracy() : Float.NaN, Math.max(0L, age));
  }

  /**
   * Best known position without waiting: the screen's navigation/recording fix (or the last one
   * it had, aged since), then the last known fixes. Without the screen Android 10+ gives no
   * location to a service that is not of type "location", so the message may say it has none.
   */
  @SuppressLint("MissingPermission")
  EmergencyPlan.Fix currentFix() {
    EmergencyPlan.Fix best = null;
    Host h = host;
    if (h != null) best = h.fix();
    else if (hostFix != null) {
      long aged = hostFix.ageMs < 0 ? -1L : hostFix.ageMs + (SystemClock.elapsedRealtime() - hostFixAt);
      best = new EmergencyPlan.Fix(hostFix.lat, hostFix.lon, hostFix.accuracyM, aged);
    }
    LocationManager locations = app.getSystemService(LocationManager.class);
    if (locations != null
        && (has(Manifest.permission.ACCESS_FINE_LOCATION) || has(Manifest.permission.ACCESS_COARSE_LOCATION))) {
      for (String provider : new String[] {LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
        try {
          Location l = locations.getLastKnownLocation(provider);
          if (l != null) best = EmergencyPlan.Fix.better(best, fixFrom(l));
        } catch (SecurityException | IllegalArgumentException ignored) {
        }
      }
    }
    return best;
  }

  /** Fresh fixes during the countdown improve the link; never blocks or delays sending. */
  @SuppressLint("MissingPermission")
  private void startSosLocationUpdates() {
    LocationManager locations = app.getSystemService(LocationManager.class);
    if (locations == null || sosLocationListener != null) return;
    if (!has(Manifest.permission.ACCESS_FINE_LOCATION) && !has(Manifest.permission.ACCESS_COARSE_LOCATION))
      return;
    // Anonymous class, not a lambda: before API 30 the framework calls every listener method.
    sosLocationListener =
        new LocationListener() {
          @Override
          public void onLocationChanged(Location l) {
            sosFix = EmergencyPlan.Fix.better(sosFix, fixFrom(l));
          }

          @Override
          public void onProviderEnabled(String p) {}

          @Override
          public void onProviderDisabled(String p) {}

          @Override
          public void onStatusChanged(String p, int s, Bundle extras) {}
        };
    for (String provider : new String[] {LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
      try {
        if (locations.isProviderEnabled(provider))
          locations.requestLocationUpdates(provider, 1000L, 0f, sosLocationListener, Looper.getMainLooper());
      } catch (SecurityException | IllegalArgumentException ignored) {
      }
    }
  }

  private void stopSosLocationUpdates() {
    LocationManager locations = app.getSystemService(LocationManager.class);
    if (locations != null && sosLocationListener != null) {
      try {
        locations.removeUpdates(sosLocationListener);
      } catch (RuntimeException ignored) {
      }
    }
    sosLocationListener = null;
  }

  // ---- SMS ---------------------------------------------------------------------------------

  /** The device can send SMS at all (SIM state aside). */
  boolean hasSmsFeature() {
    PackageManager pm = app.getPackageManager();
    return Build.VERSION.SDK_INT >= 33
        ? pm.hasSystemFeature(PackageManager.FEATURE_TELEPHONY_MESSAGING)
        : pm.hasSystemFeature(PackageManager.FEATURE_TELEPHONY);
  }

  /** SMS needs a telephony radio and a ready SIM; tablets and SIM-less phones fall back. */
  boolean canSendSms() {
    if (!hasSmsFeature()) return false;
    try {
      TelephonyManager tm = app.getSystemService(TelephonyManager.class);
      return tm == null || tm.getSimState() == TelephonyManager.SIM_STATE_READY;
    } catch (RuntimeException e) {
      return true;
    }
  }

  /** After the SMS permission prompt (manual SOS): the stored contacts, the composed message. */
  void sendSms(EmergencyPlan.Reason reason, String message) {
    sendSms(reason, contacts.load(), message);
  }

  private void sendSms(EmergencyPlan.Reason reason, List<String> list, String message) {
    lastMessage = message;
    lastReason = reason;
    if (list.isEmpty() || !has(Manifest.permission.SEND_SMS)) {
      if (appOnScreen()) sayUrgent(EmergencyPlan.fallbackSpeech(list.size(), false, true));
      escalateToShare(reason, message, true, null);
      emergencyOver();
      return;
    }
    SmsManager sms;
    try {
      sms = Build.VERSION.SDK_INT >= 31 ? app.getSystemService(SmsManager.class) : SmsManager.getDefault();
    } catch (RuntimeException e) {
      sms = null;
    }
    if (sms == null) {
      if (appOnScreen()) sayUrgent(EmergencyPlan.fallbackSpeech(list.size(), true, false));
      escalateToShare(reason, message, true, null);
      emergencyOver();
      return;
    }
    ensureSmsReceiver();
    ArrayList<String> parts = sms.divideMessage(message);
    int b = ++batch;
    EmergencyPlan.Delivery d = new EmergencyPlan.Delivery(list, parts.size());
    delivery = d;
    late = null;
    // Provisional: merges a repeated trigger while in flight; dropped if no part succeeds.
    flow.smsStarted(reason, SystemClock.elapsedRealtime());
    saveGate();
    for (int i = 0; i < list.size(); i++) {
      ArrayList<PendingIntent> sent = new ArrayList<>();
      for (int j = 0; j < parts.size(); j++) {
        Intent result =
            new Intent(ACTION_SOS_SENT).setPackage(app.getPackageName()).putExtra("batch", b).putExtra("contact", i);
        sent.add(
            PendingIntent.getBroadcast(
                app,
                (b % 1000) * 1000 + i * 100 + j,
                result,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_ONE_SHOT));
      }
      try {
        sms.sendMultipartTextMessage(list.get(i), null, parts, sent, null);
      } catch (RuntimeException e) {
        d.markFailed(i);
      }
    }
    handler.removeCallbacks(reportTimeout);
    if (d.isComplete()) reportDelivery(false);
    else handler.postDelayed(reportTimeout, REPORT_TIMEOUT_MS);
  }

  private void ensureSmsReceiver() {
    if (smsSentReceiver != null) return;
    smsSentReceiver =
        new BroadcastReceiver() {
          @Override
          public void onReceive(Context context, Intent intent) {
            partReported(
                intent.getIntExtra("batch", -1),
                intent.getIntExtra("contact", -1),
                getResultCode() == Activity.RESULT_OK);
          }
        };
    ContextCompat.registerReceiver(
        app, smsSentReceiver, new IntentFilter(ACTION_SOS_SENT), ContextCompat.RECEIVER_NOT_EXPORTED);
  }

  /** The system reports one part of a message to one person. */
  void partReported(int ofBatch, int contact, boolean ok) {
    EmergencyPlan.Delivery d = delivery == null ? late : delivery;
    if (d == null || ofBatch != batch) return;
    d.onPart(contact, ok);
    if (d.sentCount() > 0) settled(true); // one person is enough, the others may take their time
    if (!d.isComplete()) return;
    if (d == delivery) reportDelivery(false);
    else if (d.noneSent()) settled(false);
  }

  /** The end of the message, for the wristband that asked for it. Others that are under way may still reach somebody. */
  private void settled(boolean sent) {
    if (!sent && delivery != null) return;
    wrist.settled(sent, SystemClock.elapsedRealtime());
    LinkHub.get(app).sendCallResult();
  }

  private void reportDelivery(boolean timedOut) {
    handler.removeCallbacks(reportTimeout);
    EmergencyPlan.Delivery d = delivery;
    if (d == null) return;
    delivery = null;
    if (timedOut) late = d; // the wristband hears nothing until there is a report
    // Keep the gate record only when at least one SMS part really went out.
    flow.smsSettled(!d.noneSent());
    saveGate();
    boolean shareNeeded = d.noneSent() && d.unknownCount() == 0;
    if (!shareNeeded || appOnScreen()) sayUrgent(d.summary(timedOut));
    if (shareNeeded) escalateToShare(lastReason, lastMessage, true, null);
    emergencyOver();
  }

  /**
   * The countdown ticks on the main looper, which stops while the CPU sleeps: with the screen off
   * and the band's link down nothing else holds it awake (the service's lock follows the link).
   */
  private void holdAwake(long ms) {
    if (alertLock == null) {
      PowerManager pm = app.getSystemService(PowerManager.class);
      if (pm == null) return;
      alertLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "rehber:acil-geri-sayim");
      alertLock.setReferenceCounted(false);
    }
    alertLock.acquire(ms);
  }

  /** The countdown was cancelled or its message handled: release the lock, run idle waiters. */
  private void emergencyOver() {
    if (busy()) return; // another batch's SMS results are still pending
    if (alertLock != null && alertLock.isHeld()) alertLock.release();
    List<Runnable> waiting = new ArrayList<>(idleWaiters);
    idleWaiters.clear();
    for (Runnable r : waiting) r.run();
  }

  /** Runs {@code r} now, or once no countdown runs and no SMS result is pending. */
  void whenIdle(Runnable r) {
    if (!busy()) r.run();
    else idleWaiters.add(r);
  }

  /** The emergency is still under way (countdown or SMS results pending). */
  boolean busy() {
    return flow.isActive() || delivery != null;
  }

  // ---- Share-sheet fallback ----------------------------------------------------------------

  /**
   * Share-sheet fallback. On screen the chooser opens, and with {@code record} the gate counts
   * it only when it really opened. Off screen Android 10+ silently blocks activity starts, so
   * the reason is spoken ({@code backgroundSpeech}, or why SMS is impossible) and a
   * high-priority notification carries the chooser and a 112 dial action instead. Whoever comes here has
   * reached nobody, and the wristband hears it: what the user does with the chooser is not known.
   */
  void escalateToShare(
      EmergencyPlan.Reason reason, String message, boolean record, String backgroundSpeech) {
    settled(false);
    boolean onScreen = appOnScreen();
    boolean canOpenUi = onScreen || Build.VERSION.SDK_INT < Build.VERSION_CODES.Q;
    if (!onScreen) {
      String why =
          backgroundSpeech != null
              ? backgroundSpeech
              : EmergencyPlan.backgroundFailureSpeech(
                  contacts.load().size(), has(Manifest.permission.SEND_SMS), canSendSms());
      postFailureNotification(message, why);
      sayUrgent(why);
    }
    if (canOpenUi && shareText(message) && record) {
      flow.shareOpened(reason, SystemClock.elapsedRealtime());
      saveGate();
    }
  }

  /** True when the chooser was started. */
  private boolean shareText(String message) {
    Intent chooser = shareIntent(message);
    Host h = host;
    boolean started;
    if (h != null) {
      started = h.startUi(chooser);
    } else {
      try {
        app.startActivity(chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        started = true;
      } catch (ActivityNotFoundException | SecurityException e) {
        started = false;
      }
    }
    if (!started) sayUrgent("Paylaşacak uygulama bulunamadı. 112'yi aramak için 112'yi ara de.");
    return started;
  }

  /** Without "REHBER ile oku": picking it would only read the message aloud, not send it. */
  private Intent shareIntent(String message) {
    Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain");
    send.putExtra(Intent.EXTRA_TEXT, message);
    return ShareChooser.create(app, send, "Acil mesajı paylaş");
  }

  /**
   * The user can see and use this app right now (the main screen or another of its screens in
   * front, display on and unlocked); otherwise Android 10+ blocks starting the share sheet.
   */
  boolean appOnScreen() {
    Host h = host;
    boolean foreground = h != null && h.visible();
    if (!foreground) {
      ActivityManager.RunningAppProcessInfo info = new ActivityManager.RunningAppProcessInfo();
      ActivityManager.getMyMemoryState(info);
      foreground = info.importance <= ActivityManager.RunningAppProcessInfo.IMPORTANCE_FOREGROUND;
    }
    if (!foreground) return false;
    PowerManager power = app.getSystemService(PowerManager.class);
    KeyguardManager keyguard = app.getSystemService(KeyguardManager.class);
    return (power == null || power.isInteractive()) && (keyguard == null || !keyguard.isKeyguardLocked());
  }

  // ---- Notifications -----------------------------------------------------------------------

  private NotificationManager notifications() {
    NotificationManager nm = app.getSystemService(NotificationManager.class);
    if (nm == null) return null;
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !has(Manifest.permission.POST_NOTIFICATIONS))
      return null;
    NotificationChannel channel =
        new NotificationChannel(SOS_CHANNEL_ID, "Acil durum", NotificationManager.IMPORTANCE_HIGH);
    channel.setDescription(
        "Düşme ya da acil yardım geri sayımını iptal etmek için ve acil mesaj otomatik"
            + " gönderilemediğinde uyarır.");
    channel.enableVibration(true);
    channel.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
    nm.createNotificationChannel(channel); // also updates the text of an existing channel
    return nm;
  }

  private PendingIntent dialPendingIntent() {
    return PendingIntent.getActivity(
        app,
        SOS_NOTIFICATION_ID + 1,
        new Intent(Intent.ACTION_DIAL, Uri.parse("tel:112")),
        PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
  }

  /**
   * Off-screen countdown: heads-up alert (alarm category, heard under the default Do Not Disturb
   * rules) with a live countdown, "İptal" (cancels without unlocking) and "112'yi ara" (dial only).
   * Where Android allows full-screen intents it opens {@link EmergencyAlertActivity} over the lock
   * screen; elsewhere it stays a heads-up notification. No location in the text.
   */
  private void postCountdownNotification(int secondsLeft) {
    NotificationManager nm = notifications();
    if (nm == null) return;
    EmergencyPlan.Reason reason = flow.reason();
    String text = countdownText(secondsLeft, HeadlessPolicy.CancelHint.NOTIFICATION);
    PendingIntent alert =
        PendingIntent.getActivity(
            app,
            COUNTDOWN_NOTIFICATION_ID,
            new Intent(app, EmergencyAlertActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    PendingIntent cancel =
        PendingIntent.getBroadcast(
            app,
            COUNTDOWN_NOTIFICATION_ID,
            new Intent(app, EmergencyActionReceiver.class).setAction(EmergencyActionReceiver.ACTION_CANCEL),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    Notification.Action.Builder cancelAction =
        new Notification.Action.Builder(Icon.createWithResource(app, R.drawable.ic_close), "İptal", cancel);
    if (Build.VERSION.SDK_INT >= 31) cancelAction.setAuthenticationRequired(false);
    Notification n =
        new Notification.Builder(app, SOS_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_warning)
            .setContentTitle(HeadlessPolicy.alertTitle(reason) + " • geri sayım")
            .setContentText(text)
            .setStyle(new Notification.BigTextStyle().bigText(text))
            .setCategory(Notification.CATEGORY_ALARM)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setShowWhen(true)
            .setWhen(System.currentTimeMillis() + secondsLeft * 1000L)
            .setUsesChronometer(true)
            .setChronometerCountDown(true)
            .setContentIntent(alert)
            .setFullScreenIntent(alert, true)
            .addAction(cancelAction.build())
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(app, R.drawable.ic_warning), "112'yi ara", dialPendingIntent())
                    .build())
            .build();
    try {
      nm.notify(COUNTDOWN_NOTIFICATION_ID, n);
      countdownNotified = true;
    } catch (SecurityException ignored) {
      // Permission revoked between the check and the call: the spoken countdown still runs.
    }
  }

  /**
   * Heads-up notification when the emergency message could not go out while the app was off
   * screen: tapping it opens the share sheet with the message, the action dials 112 (the user
   * still presses call). The text holds no location; that stays inside the share intent.
   */
  private void postFailureNotification(String message, String why) {
    NotificationManager nm = notifications();
    if (nm == null) return;
    PendingIntent share =
        PendingIntent.getActivity(
            app,
            SOS_NOTIFICATION_ID,
            shareIntent(message),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    Notification n =
        new Notification.Builder(app, SOS_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_warning)
            .setContentTitle("Acil mesaj gönderilemedi")
            .setContentText("Dokun: acil mesajı paylaş")
            .setStyle(new Notification.BigTextStyle().bigText(why))
            // Alarm category: heard under the default Do Not Disturb rules.
            .setCategory(Notification.CATEGORY_ALARM)
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setContentIntent(share)
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(app, R.drawable.ic_share), "Mesajı paylaş", share)
                    .build())
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(app, R.drawable.ic_warning), "112'yi ara", dialPendingIntent())
                    .build())
            .setAutoCancel(true)
            .build();
    try {
      nm.notify(SOS_NOTIFICATION_ID, n);
    } catch (SecurityException ignored) {
      // Permission revoked between the check and the call: the spoken message still went out.
    }
  }

  private void cancelNotification(int id) {
    NotificationManager nm = app.getSystemService(NotificationManager.class);
    if (nm != null) nm.cancel(id);
  }

  // ---- Speech and vibration without the main screen ----------------------------------------

  /**
   * Urgent speech: the main screen's own path while it exists; otherwise a screen in front that
   * can announce it (the alert screen with TalkBack), otherwise text-to-speech, which also
   * reaches TalkBack users because a background app has no window to announce in.
   */
  private void sayUrgent(String s) {
    if (s == null || s.trim().isEmpty()) return;
    Host h = host;
    if (h != null) {
      h.sayUrgent(s);
      return;
    }
    withNobodyListening(
        s,
        said -> {
          // A live region is not read while a microphone is still closing.
          if (!Ears.closing(SystemClock.elapsedRealtime()))
            for (Display d : snapshot()) if (d.announce(said)) return;
          speak(said);
        });
  }

  private static void withNobodyListening(String s, java.util.function.Consumer<String> speech) {
    Runnable heard = Ears.close(SystemClock.elapsedRealtime());
    speech.accept(Ears.speaking(s));
    if (heard != null) heard.run();
  }

  /** Someone begins to speak to the phone: whatever speaks here or on the main screen falls silent. */
  void quiet() {
    Ears.opened();
    pendingSpeech = null;
    if (tts != null) tts.stop();
    if (host != null) host.quiet();
    SelfVoice.silence();
  }

  /** Off-screen speech for {@link RehberLinkService} (a lost link while it drives it). */
  void speakHeadless(String s) {
    if (host == null && s != null) withNobodyListening(s, this::speak);
  }

  private void speak(String s) {
    if (s == null || s.trim().isEmpty()) return;
    ensureTts();
    if (!ttsReady) {
      pendingSpeech = s; // said as soon as the engine is ready
      return;
    }
    speakNow(s);
  }

  private void ensureTts() {
    if (tts != null) return;
    ttsReady = false;
    ttsInitFailed = false;
    TextToSpeech t =
        new TextToSpeech(
            app,
            status -> {
              if (status != TextToSpeech.SUCCESS) {
                // No engine: may come synchronously, before the assignment below.
                ttsInitFailed = true;
                if (tts != null) tts.shutdown();
                tts = null;
                return;
              }
              if (tts == null) return; // released meanwhile
              tts.setLanguage(Locale.forLanguageTag("tr-TR"));
              // Alarm usage: an emergency countdown is heard even with the media volume down.
              tts.setAudioAttributes(
                  new AudioAttributes.Builder()
                      .setUsage(AudioAttributes.USAGE_ALARM)
                      .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                      .build());
              ttsReady = true;
              String p = pendingSpeech;
              pendingSpeech = null;
              if (p != null) speakNow(p);
            });
    if (ttsInitFailed) {
      t.shutdown(); // tried again on the next speech
      return;
    }
    tts = t;
  }

  private void speakNow(String s) {
    if (tts == null) return;
    Bundle params = new Bundle();
    params.putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, 1.0f);
    String text = TrSpeechNormalizer.forTts(s);
    int max = TextToSpeech.getMaxSpeechInputLength();
    if (text.length() > max) text = text.substring(0, max);
    tts.speak(text, TextToSpeech.QUEUE_FLUSH, params, "rehber-acil");
  }

  /** Warms up text-to-speech while the service runs without the screen (no first-word delay). */
  void prepareSpeech() {
    if (host == null) ensureTts();
  }

  /** The service stopped: free the speech engine unless an emergency still runs. */
  void releaseSpeech() {
    if (busy() || tts == null) return;
    tts.stop();
    tts.shutdown();
    tts = null;
    ttsReady = false;
    pendingSpeech = null;
  }

  @SuppressWarnings("deprecation") // vibrate(effect, AudioAttributes) before Android 13
  private void vibrate(long ms) {
    Vibrator v;
    if (Build.VERSION.SDK_INT >= 31) {
      VibratorManager vm = app.getSystemService(VibratorManager.class);
      v = vm == null ? null : vm.getDefaultVibrator();
    } else {
      v = app.getSystemService(Vibrator.class);
    }
    if (v == null || !v.hasVibrator()) return;
    VibrationEffect effect = VibrationEffect.createOneShot(ms, VibrationEffect.DEFAULT_AMPLITUDE);
    try {
      // Alarm usage: a background app's vibration is not dropped.
      if (Build.VERSION.SDK_INT >= 33)
        v.vibrate(effect, VibrationAttributes.createForUsage(VibrationAttributes.USAGE_ALARM));
      else
        v.vibrate(
            effect, new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build());
    } catch (RuntimeException ignored) {
    }
  }

  // ---- Small helpers -----------------------------------------------------------------------

  private boolean has(String permission) {
    return app.checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED;
  }

  private UserProfile profile() {
    SharedPreferences prefs = app.getSharedPreferences("rehber_prefs", Context.MODE_PRIVATE);
    return UserProfile.fromName(prefs.getString("user_profile", UserProfile.STANDARD.name()));
  }

  private void saveGate() {
    contacts.saveGate(flow.gate(), bootId());
  }

  /** Boot counter for the persisted gate's elapsed-realtime stamps (-1 when unavailable). */
  private long bootId() {
    try {
      return Settings.Global.getInt(app.getContentResolver(), Settings.Global.BOOT_COUNT, -1);
    } catch (RuntimeException e) {
      return -1L;
    }
  }
}
