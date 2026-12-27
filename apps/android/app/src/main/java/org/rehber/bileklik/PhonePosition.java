package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.content.Context;
import android.content.SharedPreferences;
import android.location.Location;
import android.location.LocationListener;
import android.location.LocationManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;

/**
 * Reads the phone's position while a wristband without a receiver asks for it, and hands it to the
 * link; what goes and when is {@link PositionFeed}'s. One per process, called by {@link LinkHub}, so
 * it serves the screen and {@link RehberLinkService} alike. The position is neither stored nor sent
 * anywhere else.
 *
 * <p>Android gives it with the screen off only to a foreground service that already had the location
 * type when the app was last on screen ({@link BackgroundPolicy#wantsLocation}), and never without
 * the permission: then nothing is written and the wristband says that it has no position.
 */
final class PhonePosition implements LinkHub.PositionSink {
  /** In rehber_prefs: the address of the last wristband that can take the position, nothing else. */
  private static final String PREF_BAND = "position_band", PREFS = "rehber_prefs";
  private static final long EVERY_MS = 1_000L;
  private static final String[] PROVIDERS = {LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER};

  private final Context app;
  private final LinkHub hub;
  private final Handler main = new Handler(Looper.getMainLooper());
  private final PositionFeed feed = new PositionFeed();
  private final Runnable tick = this::follow;
  /** Registered while the wristband asks, null otherwise. */
  private LocationListener listener;

  PhonePosition(Context app, LinkHub hub) {
    this.app = app;
    this.hub = hub;
  }

  /** This wristband has shown that it can ask for the position. */
  static boolean mayAsk(Context c, String band) {
    return BackgroundPolicy.bandAsksPosition(
        c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(PREF_BAND, ""), band);
  }

  @Override
  public void linked(boolean up) {
    if (up) {
      remember(hub.connectedAddress(), hub.takesPosition());
      return;
    }
    feed.stop();
    follow();
  }

  private void remember(String band, boolean takes) {
    if (band == null || mayAsk(app, band) == takes) return;
    SharedPreferences.Editor e = app.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit();
    if (takes) e.putString(PREF_BAND, band);
    else e.remove(PREF_BAND); // other firmware since
    e.apply();
  }

  @Override
  public void wanted(boolean want) {
    feed.wanted(want && hub.takesPosition(), SystemClock.elapsedRealtime());
    follow();
  }

  /** After every request, every position and once a second. */
  private void follow() {
    main.removeCallbacks(tick);
    long now = SystemClock.elapsedRealtime();
    if (!feed.active(now)) {
      stopReading();
      feed.stop();
      hub.forgetPosition();
      return;
    }
    if (listener == null) startReading();
    byte[] packet = feed.due(now);
    if (packet != null) hub.sendPosition(packet);
    main.postDelayed(tick, EVERY_MS);
  }

  /** Without the permission nothing begins; the next second tries again. */
  @SuppressLint("MissingPermission")
  private void startReading() {
    LocationManager locations = app.getSystemService(LocationManager.class);
    if (locations == null) return;
    // Anonymous class, not a lambda: before API 30 the framework calls every listener method.
    LocationListener l =
        new LocationListener() {
          @Override
          public void onLocationChanged(Location fix) {
            if (listener != this) return; // on its way when the wristband let go
            feed.add(read(fix), SystemClock.elapsedRealtime());
            follow();
          }

          @Override
          public void onProviderEnabled(String p) {}

          @Override
          public void onProviderDisabled(String p) {}

          @Override
          public void onStatusChanged(String p, int s, Bundle extras) {}
        };
    for (String provider : PROVIDERS) {
      try {
        // Also while it is switched off: it begins when the user switches it on.
        locations.requestLocationUpdates(provider, EVERY_MS, 0f, l, Looper.getMainLooper());
        listener = l;
        feed.add(read(locations.getLastKnownLocation(provider)), SystemClock.elapsedRealtime());
      } catch (SecurityException | IllegalArgumentException ignored) {
        // no permission, or no such provider on this phone
      }
    }
  }

  private void stopReading() {
    if (listener == null) return;
    LocationManager locations = app.getSystemService(LocationManager.class);
    if (locations != null) locations.removeUpdates(listener);
    listener = null;
  }

  @SuppressWarnings("deprecation") // isFromMockProvider: before Android 12
  private static PositionFeed.Fix read(Location l) {
    if (l == null) return null;
    return new PositionFeed.Fix(
        l.getProvider(),
        l.getLatitude(),
        l.getLongitude(),
        l.hasAccuracy() ? l.getAccuracy() : Double.NaN,
        l.hasSpeed() ? l.getSpeed() : Double.NaN,
        l.hasBearing() ? l.getBearing() : Double.NaN,
        l.hasBearingAccuracy() ? l.getBearingAccuracyDegrees() : Double.NaN,
        Build.VERSION.SDK_INT >= 31 ? l.isMock() : l.isFromMockProvider(),
        l.getElapsedRealtimeNanos() / 1_000_000L);
  }
}
