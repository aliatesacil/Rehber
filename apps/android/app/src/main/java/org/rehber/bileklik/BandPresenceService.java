package org.rehber.bileklik;

import android.companion.AssociationInfo;
import android.companion.CompanionDeviceManager;
import android.companion.CompanionDeviceService;
import android.companion.DevicePresenceEvent;
import android.net.MacAddress;
import androidx.annotation.RequiresApi;

/**
 * The system tells REHBER when the associated wristband comes into or leaves Bluetooth range
 * (CompanionDeviceManager presence, Android 12+; bound only by the system through
 * BIND_COMPANION_DEVICE_SERVICE). It records it in {@link BandPresence} (MainActivity's pulse
 * reconnects with it while it drives the link) and tells {@link RehberLinkService}: running, it
 * connects at once when it drives the link itself (the app swiped away); not running, it may be
 * started from the background for that band, in background mode and with "Yakındaki cihazlar"
 * granted ({@link HeadlessPolicy#startOnPresence}). No screen opens; no network, no data.
 */
@RequiresApi(31)
public final class BandPresenceService extends CompanionDeviceService {
  private void report(String address, boolean near) {
    BandPresence.report(address, near);
    RehberLinkService.onPresence(this, address, near);
  }

  @Override
  @SuppressWarnings("deprecation") // Android 12: address callbacks
  public void onDeviceAppeared(String address) {
    report(address, true);
  }

  @Override
  @SuppressWarnings("deprecation")
  public void onDeviceDisappeared(String address) {
    report(address, false);
  }

  @Override
  @RequiresApi(33)
  @SuppressWarnings("deprecation") // Android 16: onDevicePresenceEvent below
  public void onDeviceAppeared(AssociationInfo info) {
    MacAddress mac = info.getDeviceMacAddress();
    if (mac != null) report(mac.toString(), true);
  }

  @Override
  @RequiresApi(33)
  @SuppressWarnings("deprecation") // Android 16: onDevicePresenceEvent below
  public void onDeviceDisappeared(AssociationInfo info) {
    MacAddress mac = info.getDeviceMacAddress();
    if (mac != null) report(mac.toString(), false);
  }

  /**
   * Android 16+: the band is observed per association id (AndroidCompanionGateway) and reported
   * here; the id is turned back into the band's address. A report that also comes through an
   * older callback is harmless (BandPresence keeps a state, a running connect is not repeated).
   */
  @Override
  @RequiresApi(36)
  public void onDevicePresenceEvent(DevicePresenceEvent event) {
    Boolean near = CompanionPairing.presenceNear(event.getEvent());
    if (near == null) return;
    CompanionDeviceManager m = getSystemService(CompanionDeviceManager.class);
    if (m == null) return;
    try {
      for (AssociationInfo a : m.getMyAssociations()) {
        MacAddress mac = a.getDeviceMacAddress();
        if (a.getId() == event.getAssociationId() && mac != null) {
          report(mac.toString(), near);
          return;
        }
      }
    } catch (RuntimeException ignored) {
      // associations unreadable: no report
    }
  }
}
