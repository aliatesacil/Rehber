package org.rehber.bileklik;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/**
 * "İptal" in the emergency countdown notification (not exported: only this app's own
 * PendingIntent reaches it). Works on the lock screen without unlocking and whether or not the
 * main screen exists; a stale notification (the process was restarted, so no countdown runs) is
 * simply removed.
 */
public final class EmergencyActionReceiver extends BroadcastReceiver {
  static final String ACTION_CANCEL = "org.rehber.bileklik.SOS_CANCEL";

  @Override
  public void onReceive(Context context, Intent intent) {
    if (intent != null && ACTION_CANCEL.equals(intent.getAction()))
      EmergencyCenter.get(context).cancelByUser();
  }
}
