package org.rehber.bileklik;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.bluetooth.BluetoothDevice;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.os.SystemClock;
import androidx.core.app.ServiceCompat;
import androidx.core.content.ContextCompat;

/**
 * Foreground service for the optional "Arka planda çalış" mode. While it runs (ongoing
 * notification with a "Durdur" action) it keeps the process, the one wristband link ({@link
 * LinkHub}) and the emergency flow ({@link EmergencyCenter}) alive, also after the main screen is
 * gone: swiping the app away or pressing back no longer ends it ({@code stopWithTask="false"});
 * "Durdur" or turning the mode off does.
 *
 * <ul>
 *   <li>Exactly one side keeps the link alive ({@link HeadlessPolicy#linkDriver}): MainActivity's
 *       pulse while it runs, otherwise this service's own 2 s pulse (heartbeat, 12 s silence
 *       check, reconnects with {@link BandPresence}'s rules).
 *   <li>Fall and SOS events never depend on that: {@link LinkHub} hands each packet once to
 *       {@link EmergencyCenter}, which runs the countdown, the notification with "İptal" and the
 *       SMS to the user's emergency contacts. 112 is only ever dialled, never called.
 *   <li>With an associated band (CompanionDeviceManager, Android 12+) a "near" report may start
 *       this service from the background ({@link #onPresence}, {@link
 *       HeadlessPolicy#startOnPresence}) and connect at once.
 * </ul>
 *
 * <p>Its types: {@code connectedDevice}, plus {@code location} / {@code microphone} only while
 * MainActivity's phone navigation / sound monitor run (those keep while-in-use access with the
 * screen off). For a wristband that borrows the phone's position ({@link PhonePosition}) it has
 * {@code location} from the start and keeps it without the screen, because Android does not give it
 * later; started by a "near" report from the background it cannot have it. Otherwise only {@code
 * connectedDevice} is left without the screen. A partial wake lock keeps the heartbeat alive per
 * {@link BackgroundPolicy#needsWakeLock}.
 *
 * <p>Such a wristband has its Bluetooth off between walks: the pulse then does not try again and
 * again but leaves one waiting connection with Android ({@link BleLink#awaitAddress}) and sleeps.
 *
 * <p>Main thread only; same process as MainActivity.
 */
public final class RehberLinkService extends Service {
  static final String CHANNEL_ID = "rehber_background";
  static final int NOTIFICATION_ID = 7;
  static final String ACTION_UPDATE = "org.rehber.bileklik.BACKGROUND_UPDATE";
  static final String ACTION_STOP = "org.rehber.bileklik.BACKGROUND_STOP";
  static final String EXTRA_TYPES = "types";
  /** The band address a presence report started the service for: connect to it at once. */
  static final String EXTRA_PRESENT = "present";
  /** Safety net only: the lock is renewed on every update while it is needed. */
  private static final long WAKE_LOCK_MS = 10 * 60_000L;
  /** Also the wristband's proof that the phone has its SOS, see MainActivity's pulse. */
  private static final long PULSE_MS = 2000L;
  private static final String PREFS = "rehber_prefs";

  private static RehberLinkService running;
  private static Runnable onUserStop;
  /** MainActivity's pulse runs (on screen, or off screen in background mode). */
  private static boolean screenDriving;
  private static BackgroundPolicy.State state =
      new BackgroundPolicy.State(false, false, false, false, false);

  private final Handler handler = new Handler(Looper.getMainLooper());
  private PowerManager.WakeLock wakeLock;
  private int types;
  private boolean foreground;
  private BleLink link;
  private boolean pulsing;
  private long lastReconnectAt = 0L;
  /** The keeper's view of the link: ready, and whether an established link just dropped. */
  private boolean linked, dropToSay;
  /** Stopping was asked for during an emergency: stop once it is over. */
  private boolean stopPending;

  /** Holds the link open while the service runs; band events reach EmergencyCenter via LinkHub. */
  private final BleLink.Listener keeper =
      new BleLink.Listener() {
        @Override
        public void status(String s) {
          // Off screen a lost link is spoken once: fall and SOS alerts depend on it.
          String say = HeadlessPolicy.linkLostSpeech(driver(), s, dropToSay);
          if (say == null) return;
          dropToSay = false;
          EmergencyCenter.get(RehberLinkService.this).speakHeadless(say);
        }

        @Override
        public void event(byte[] p) {
          // Fall / SOS / cancel: EmergencyCenter gets them once from LinkHub's safety sink.
        }

        @Override
        public void ready(boolean r) {
          // BleLink reports ready(false) before the status that says why.
          dropToSay = !r && linked;
          linked = r;
          if (driver() != HeadlessPolicy.Driver.SERVICE) return;
          if (r) refreshOwnState();
          else handler.post(linkEnded);
        }

        @Override
        public void found(BluetoothDevice d) {}
      };

  /** Waits for the wristband again before the wake lock goes; posted, because the link is still closing. */
  private final Runnable linkEnded =
      () -> {
        if (driver() != HeadlessPolicy.Driver.SERVICE || link == null) return;
        waitForBand();
        refreshOwnState();
      };

  private final Runnable pulse =
      new Runnable() {
        @Override
        public void run() {
          if (driver() != HeadlessPolicy.Driver.SERVICE || link == null) {
            pulsing = false;
            return;
          }
          long now = SystemClock.elapsedRealtime();
          SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
          String band = p.getString("last_ble_address", "");
          String companion = CompanionPairing.normalize(p.getString(CompanionPairing.PREF_ADDRESS, ""));
          boolean ready = link.isReady();
          boolean connecting = !ready && link.connectedAddress() != null;
          if (!PhonePosition.mayAsk(RehberLinkService.this, band) && HeadlessPolicy.serviceReconnect(
              bluetoothGranted(RehberLinkService.this),
              ready,
              connecting,
              band,
              BandPresence.observing(Build.VERSION.SDK_INT, companion, band),
              BandPresence.state(band),
              now - lastReconnectAt)) {
            lastReconnectAt = now;
            link.connectAddress(band);
          }
          switch (HeadlessPolicy.beat(link.isReady(), now - link.lastReceive())) {
            case DROP:
              boolean rests = link.rests();
              link.disconnect();
              dropToSay = false; // said here, not again by a later status
              if (!rests)
                EmergencyCenter.get(RehberLinkService.this).speakHeadless(HeadlessPolicy.SILENT_BAND_SPEECH);
              break;
            case HEARTBEAT:
              link.send(Protocol.HEARTBEAT);
              break;
            default:
              break;
          }
          waitForBand();
          refreshOwnState();
          handler.postDelayed(this, PULSE_MS);
        }
      };

  static boolean isRunning() {
    return running != null;
  }

  /** Called when the user presses "Durdur" in the notification. */
  static void setOnUserStop(Runnable r) {
    onUserStop = r;
  }

  /**
   * MainActivity reports whether its pulse runs (visible, or off screen in background mode). When
   * it stops — the screen paused without background mode, or destroyed — and the service runs,
   * the service's pulse takes over the link.
   */
  static void setScreenDriving(boolean driving) {
    if (screenDriving == driving) return;
    screenDriving = driving;
    RehberLinkService s = running;
    if (s != null) s.driverChanged();
  }

  /**
   * Starts the service or changes its types. From MainActivity only while it is in the foreground
   * (Android 12+ refuses starts from the background and Android 11+ grants location and
   * microphone types only then), or from {@link #onPresence} under the companion exemption.
   * Returns false when the system refused.
   */
  static boolean start(Context c, int types, BackgroundPolicy.State now) {
    return start(c, types, now, null);
  }

  private static boolean start(Context c, int types, BackgroundPolicy.State now, String present) {
    state = now;
    Intent i = new Intent(c, RehberLinkService.class).setAction(ACTION_UPDATE).putExtra(EXTRA_TYPES, types);
    if (present != null) i.putExtra(EXTRA_PRESENT, present);
    try {
      ContextCompat.startForegroundService(c, i);
      return true;
    } catch (IllegalStateException | SecurityException e) {
      return false;
    }
  }

  /**
   * MainActivity's state for the notification text and the wake lock; nothing happens when not
   * running. Ignored while the service drives the link itself (it then keeps its own state).
   */
  static void update(BackgroundPolicy.State now) {
    RehberLinkService s = running;
    if (s != null && s.driver() == HeadlessPolicy.Driver.SERVICE) return;
    boolean changed = !now.equals(state);
    state = now;
    if (s != null) s.apply(changed);
  }

  /**
   * Stops the service; during an emergency (countdown running or SMS results pending) only once
   * it is over, so the process, the wake lock and the countdown survive "Durdur" or the mode
   * being turned off ({@link HeadlessPolicy#stopServiceNow}).
   */
  static void stop(Context c) {
    RehberLinkService s = running;
    if (s != null && !HeadlessPolicy.stopServiceNow(EmergencyCenter.get(c).busy())) {
      s.stopAfterEmergency();
      return;
    }
    c.stopService(new Intent(c, RehberLinkService.class));
  }

  private void stopAfterEmergency() {
    if (stopPending) return;
    stopPending = true;
    EmergencyCenter.get(this).whenIdle(
        () -> {
          if (running == this) stopSelf();
        });
  }

  private void stopSelfOrWait() {
    if (HeadlessPolicy.stopServiceNow(EmergencyCenter.get(this).busy())) stopSelf();
    else stopAfterEmergency();
  }

  /**
   * From {@link BandPresenceService}: the associated band came near or went away. Running: connect
   * now if the service drives the link. Not running: may start it from the background, for that
   * band only, in background mode and with "Yakındaki cihazlar" granted.
   */
  static void onPresence(Context c, String address, boolean near) {
    RehberLinkService s = running;
    if (s != null) {
      s.presence(address, near);
      return;
    }
    SharedPreferences p = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    int sdk = Build.VERSION.SDK_INT;
    boolean bt = bluetoothGranted(c);
    String band = p.getString("last_ble_address", "");
    if (!HeadlessPolicy.startOnPresence(
        sdk,
        p.getBoolean(BackgroundPolicy.PREF_KEY, false),
        bt,
        near,
        CompanionPairing.normalize(p.getString(CompanionPairing.PREF_ADDRESS, "")),
        band,
        address,
        false)) return;
    // From the background only connectedDevice: while-in-use types need the screen.
    int t = BackgroundPolicy.serviceTypes(sdk, bt, false, false, false, false);
    if (!BackgroundPolicy.canStart(sdk, t)) return;
    start(c, t, new BackgroundPolicy.State(false, false, false, false, true), band);
  }

  private static boolean bluetoothGranted(Context c) {
    return Build.VERSION.SDK_INT < 31
        || c.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED;
  }

  private static boolean locationGranted(Context c) {
    return c.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
        || c.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
  }

  private HeadlessPolicy.Driver driver() {
    return HeadlessPolicy.linkDriver(screenDriving, running == this);
  }

  @Override
  public void onCreate() {
    super.onCreate();
    running = this;
    NotificationManager nm = getSystemService(NotificationManager.class);
    if (nm != null) {
      NotificationChannel ch =
          new NotificationChannel(CHANNEL_ID, "Arka planda çalışma", NotificationManager.IMPORTANCE_LOW);
      ch.setDescription(
          "Bileklik bağlantısı, düşme ve acil uyarısı, rota takibi ve çevre sesi ekran kapalıyken"
              + " ya da uygulama kapatılmışken sürerken görünür.");
      nm.createNotificationChannel(ch);
    }
    // The one link of the process stays open while the service runs, with or without the screen.
    link = LinkHub.get(this).attach(keeper);
    linked = link != null && link.isReady();
  }

  @Override
  public int onStartCommand(Intent intent, int flags, int startId) {
    if (intent != null && ACTION_STOP.equals(intent.getAction())) {
      // "Durdur": the mode goes off whether or not the main screen still exists.
      getSharedPreferences(PREFS, MODE_PRIVATE).edit().putBoolean(BackgroundPolicy.PREF_KEY, false).apply();
      Runnable r = onUserStop;
      stopSelfOrWait();
      if (r != null) r.run();
      return START_NOT_STICKY;
    }
    if (intent != null) types = intent.getIntExtra(EXTRA_TYPES, types);
    try {
      ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(), types);
      foreground = true;
    } catch (RuntimeException refused) {
      // A permission was withdrawn meanwhile (SecurityException) or the start came too late.
      stopSelf();
      return START_NOT_STICKY;
    }
    driverChanged();
    String present = intent == null ? null : intent.getStringExtra(EXTRA_PRESENT);
    if (present != null) presence(present, true);
    apply(false);
    return START_NOT_STICKY;
  }

  /** Swiped from recents: keeps running in background mode (the link and fall/SOS go on). */
  @Override
  public void onTaskRemoved(Intent rootIntent) {
    boolean mode = getSharedPreferences(PREFS, MODE_PRIVATE).getBoolean(BackgroundPolicy.PREF_KEY, false);
    if (!HeadlessPolicy.keepServiceWithoutScreen(mode)) stopSelfOrWait();
    super.onTaskRemoved(rootIntent);
  }

  /** The screen started or stopped driving the link. */
  private void driverChanged() {
    if (driver() == HeadlessPolicy.Driver.SERVICE) {
      if (pulsing) return;
      pulsing = true;
      handler.removeCallbacks(pulse);
      handler.postDelayed(pulse, PULSE_MS);
      narrowTypes();
      EmergencyCenter.get(this).prepareSpeech();
      refreshOwnState();
    } else {
      pulsing = false;
      handler.removeCallbacks(pulse);
    }
    apply(true); // the notification line says whether alerts are handled without the screen
  }

  /** {@link BandPresence#shouldWait}; the service runs only in background mode. */
  private void waitForBand() {
    String band = getSharedPreferences(PREFS, MODE_PRIVATE).getString("last_ble_address", "");
    if (BandPresence.shouldWait(
        true, link.isReady(), link.isBusy(), PhonePosition.mayAsk(this, band), link.msSinceItCame()))
      link.awaitAddress(band); // false while Bluetooth is off or the pairing is gone: the next pulse looks again
  }

  /** The band came near while the service runs. */
  private void presence(String address, boolean near) {
    if (link == null) return;
    SharedPreferences p = getSharedPreferences(PREFS, MODE_PRIVATE);
    String band = p.getString("last_ble_address", "");
    boolean ready = link.isReady();
    if (HeadlessPolicy.serviceConnectOnAppear(
        driver(),
        bluetoothGranted(this),
        near,
        CompanionPairing.normalize(p.getString(CompanionPairing.PREF_ADDRESS, "")),
        band,
        address,
        Build.VERSION.SDK_INT,
        ready,
        !ready && link.connectedAddress() != null)) {
      lastReconnectAt = SystemClock.elapsedRealtime();
      link.connectAddress(band);
    }
  }

  /**
   * Without the screen the microphone type has no user any more, and the location type only a
   * wristband that borrows the position (narrowing is allowed from the background; widening is not).
   */
  private void narrowTypes() {
    if (!foreground) return;
    int sdk = Build.VERSION.SDK_INT;
    String band = getSharedPreferences(PREFS, MODE_PRIVATE).getString("last_ble_address", "");
    int narrow =
        BackgroundPolicy.typesWithoutScreen(
            sdk, bluetoothGranted(this), locationGranted(this), PhonePosition.mayAsk(this, band), types);
    if (narrow == types || !BackgroundPolicy.canStart(sdk, narrow)) return;
    try {
      ServiceCompat.startForeground(this, NOTIFICATION_ID, notification(), narrow);
      types = narrow;
    } catch (RuntimeException ignored) {
      // Keep the old types; they only cost a little.
    }
  }

  /** The service's own state while it drives the link: the notification line and the wake lock. */
  private void refreshOwnState() {
    BackgroundPolicy.State now =
        new BackgroundPolicy.State(link != null && link.isReady(), false, false, false, true);
    boolean changed = !now.equals(state);
    state = now;
    apply(changed);
  }

  private void apply(boolean notificationChanged) {
    if (notificationChanged && foreground) {
      NotificationManager nm = getSystemService(NotificationManager.class);
      if (nm != null) nm.notify(NOTIFICATION_ID, notification());
    }
    if (BackgroundPolicy.needsWakeLock(state)) {
      if (wakeLock == null) {
        PowerManager pm = getSystemService(PowerManager.class);
        if (pm == null) return;
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "rehber:bileklik-baglantisi");
        wakeLock.setReferenceCounted(false);
      }
      wakeLock.acquire(WAKE_LOCK_MS);
    } else {
      releaseWakeLock();
    }
  }

  private void releaseWakeLock() {
    if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
  }

  private Notification notification() {
    Intent open = getPackageManager().getLaunchIntentForPackage(getPackageName());
    if (open == null) open = new Intent(this, MainActivity.class);
    PendingIntent openPi =
        PendingIntent.getActivity(
            this, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    PendingIntent stopPi =
        PendingIntent.getService(
            this,
            1,
            new Intent(this, RehberLinkService.class).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    Notification.Builder b =
        new Notification.Builder(this, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_watch)
            .setContentTitle("Rehber arka planda çalışıyor")
            .setContentText(HeadlessPolicy.serviceText(state, screenDriving))
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setCategory(Notification.CATEGORY_SERVICE)
            .setContentIntent(openPi)
            .addAction(
                new Notification.Action.Builder(
                        Icon.createWithResource(this, R.drawable.ic_stop), "Durdur", stopPi)
                    .build());
    if (Build.VERSION.SDK_INT >= 31)
      b.setForegroundServiceBehavior(Notification.FOREGROUND_SERVICE_IMMEDIATE);
    return b.build();
  }

  @Override
  public void onDestroy() {
    handler.removeCallbacks(pulse);
    handler.removeCallbacks(linkEnded);
    pulsing = false;
    foreground = false;
    releaseWakeLock();
    if (running == this) running = null;
    // Closes the link if nobody else uses it (the screen keeps it while it exists).
    LinkHub.get(this).detach(keeper, false);
    link = null;
    EmergencyCenter.get(this).releaseSpeech();
    super.onDestroy();
  }

  @Override
  public IBinder onBind(Intent intent) {
    return null;
  }
}
