package org.rehber.bileklik;

/**
 * Is the end of the link a loss, or does the wristband only rest? One that borrows the phone's
 * position keeps its Bluetooth off and switches it on for a walk (docs/architecture/YOL_TARIFI.md
 * §5). Its going is a loss only when it was still asking for the position and did not close the link
 * itself; between walks its own Wi-Fi carries fall and SOS. For every other wristband the end of the
 * link stays what it was: a loss that is said. {@link BleLink} asks; main thread only.
 */
final class BandRest {
  /** Status texts; the speech paths of the screen and the service speak only "kesildi". */
  static final String CLOSED = "Bileklik Bluetooth'unu kapattı.",
      NOT_REACHED = "Bileklikle bağlantı kurulamadı.";
  /** GATT_CONN_TERMINATE_PEER_USER: the other side closed the link on purpose. */
  private static final int CLOSED_BY_BAND = 19;

  private boolean asksPosition, asking;
  private long askedMs;

  /** A link is up; {@code asksPosition}: the wristband has the {@link Protocol#LOC} characteristic. */
  void linked(boolean asksPosition) {
    this.asksPosition = asksPosition;
    asking = false;
  }

  void received(byte[] event, long nowMs) {
    int want = Protocol.locationWanted(event);
    if (want < 0) return;
    asking = want == 1;
    askedMs = nowMs;
  }

  /** No walk is under way: this wristband may go silent. */
  boolean resting(long nowMs) {
    return asksPosition && !(asking && nowMs - askedMs < PositionFeed.LEASE_MS);
  }

  /** The link has ended with this GATT status. */
  boolean normalEnd(int status, long nowMs) {
    return asksPosition && (status == CLOSED_BY_BAND || resting(nowMs));
  }
}
