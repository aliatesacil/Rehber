package org.rehber.bileklik;

/**
 * Pairing before the first write, and once more the write that the wristband refused because the
 * link was not encrypted. The wristband asks for the pairing itself as soon as it is connected, so
 * it may already be running or done when the phone gets to it. Older wristband software that takes
 * writes without encryption refuses nothing. Main looper only.
 */
final class BondGate {
  interface Phone {
    /** {@code BluetoothDevice.BOND_*}. */
    int bondState();

    boolean createBond();
  }

  private static final int BOND_NONE = 10, BOND_BONDED = 12;

  private final Phone phone;
  /** The one in flight, or the one that waits for the pairing. */
  private Runnable write;
  private boolean waiting, repeated;

  BondGate(Phone phone) {
    this.phone = phone;
  }

  /** GATT insufficient authentication, insufficient encryption, Android's authentication failure. */
  static boolean asksForPairing(int status) {
    return status == 5 || status == 15 || status == 137;
  }

  /** Runs {@code write} now or when the pairing is done; false when the pairing cannot begin. */
  boolean whenPaired(Runnable write) {
    this.write = write;
    int state = phone.bondState();
    waiting = state != BOND_BONDED;
    // createBond() is also false when the wristband was quicker and the pairing already runs.
    if (state == BOND_NONE && !phone.createBond() && phone.bondState() == BOND_NONE) {
      reset();
      return false;
    }
    if (!waiting) write.run();
    return true;
  }

  /** This write leaves the phone; {@code write} sends the same again. */
  void sending(Runnable write) {
    this.write = write;
  }

  /** True when the refused write goes once more, now or after the pairing ({@link #waiting()}). */
  boolean refused(int status) {
    if (write == null || repeated || !asksForPairing(status)) {
      accepted();
      return false;
    }
    repeated = true;
    return whenPaired(write);
  }

  boolean waiting() {
    return waiting;
  }

  /** The write has its answer. */
  void accepted() {
    write = null;
    repeated = false;
  }

  /** The phone's news that the pairing is done; it may come late, when nothing waits for it any more. */
  void bonded() {
    if (!waiting) return;
    waiting = false;
    write.run();
  }

  /** The connection has ended. */
  void reset() {
    accepted();
    waiting = false;
  }
}
