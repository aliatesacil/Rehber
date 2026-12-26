package org.rehber.bileklik;

import android.content.Intent;
import android.content.IntentSender;
import java.util.List;

/**
 * The few CompanionDeviceManager calls REHBER needs, behind an interface so screens stay testable
 * and devices without CDM simply report {@link #available()} false ({@link AndroidCompanionGateway}
 * on the phone). Main thread.
 */
interface CompanionGateway {
  /** Outcome of {@link #associate}; exactly one of {@code created} / {@code failed} at the end. */
  interface Result {
    /** Show the system dialog: {@code startIntentSenderForResult(sender, …)}. */
    void pending(IntentSender sender);

    /** Associated (uppercase MAC). */
    void created(String address);

    /** Speakable Turkish reason (no device found, declined, not supported …). */
    void failed(String reason);
  }

  /** CDM exists on this phone (feature {@code android.software.companion_device_setup}). */
  boolean available();

  /** Addresses this app is associated with (uppercase MACs; empty when none or unavailable). */
  List<String> associations();

  void associate(CompanionPairing.Plan plan, Result result);

  /** The associated address in the dialog's result intent, or null (API 26–32 path). */
  String addressFromResult(Intent data);

  /** Removes the association (and stops presence observation); false when it failed. */
  boolean disassociate(String address);

  /** Starts presence observation for an associated band (API 31+); false when not possible. */
  boolean observePresence(String address);
}
