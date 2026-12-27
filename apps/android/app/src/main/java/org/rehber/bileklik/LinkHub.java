package org.rehber.bileklik;

import android.bluetooth.BluetoothDevice;
import android.content.Context;
import java.util.ArrayList;
import java.util.List;

/**
 * The one {@link BleLink} of this process, shared by MainActivity, the setup screen and {@link
 * RehberLinkService} so opening "Bileklik kurulumu" reuses the live connection instead of opening
 * a second GATT client, and the service keeps exactly that link when the screen is gone.
 * Callbacks arrive on the main looper and go to every attached listener in attach order; safety
 * events go once to the {@link SafetySink} first. The link closes when the last listener detaches.
 *
 * <p>Main thread only.
 */
public final class LinkHub implements BleLink.Listener {
  /** Opens and closes the real link; replaced in unit tests. */
  interface Backend {
    BleLink open(BleLink.Listener events);

    void close(BleLink link);
  }

  /**
   * Receives the band's safety events (fall, SOS and what may cancel them, {@link
   * EmergencyFlow#isSafetyEvent}) exactly once per packet, before any listener: however many
   * screens or services listen, only {@link EmergencyCenter} acts on them.
   */
  interface SafetySink {
    /** {@code msSincePhoneStop}: {@link BleLink#msSinceStopWritten}, Long.MAX_VALUE when unknown. */
    void safetyEvent(byte[] packet, long msSincePhoneStop);
  }

  /**
   * Hears, exactly once and before any listener, what the phone's position depends on: a link that
   * begins or ends, and the wristband that asks for the position or lets go ({@link
   * Protocol#EVT_LOCATION_WANTED}). {@link PhonePosition}; unlike a listener it holds no link open.
   */
  interface PositionSink {
    void linked(boolean up);

    void wanted(boolean want);
  }

  private static LinkHub instance;

  private final Backend backend;
  private final List<BleLink.Listener> listeners = new ArrayList<>();
  private BleLink link;
  private boolean open;
  private SafetySink safety;
  private PositionSink position;

  LinkHub(Backend backend) {
    this.backend = backend;
  }

  public static LinkHub get(Context context) {
    if (instance == null) {
      final Context app = context.getApplicationContext();
      instance =
          new LinkHub(
              new Backend() {
                @Override
                public BleLink open(BleLink.Listener events) {
                  // Installs the safety sink before the first packet can arrive.
                  return new BleLink(app, events, EmergencyCenter.get(app).wrist);
                }

                @Override
                public void close(BleLink l) {
                  if (l != null) l.close();
                }
              });
      instance.setPositionSink(new PhonePosition(app, instance));
    }
    return instance;
  }

  /** Registers a listener and returns the shared link, opening it on first use. */
  public BleLink attach(BleLink.Listener l) {
    if (l != null && !listeners.contains(l)) listeners.add(l);
    if (!open) {
      link = backend.open(this);
      open = true;
    }
    return link;
  }

  /**
   * Unregisters; the link is closed (disconnecting the band) when nobody is left, unless
   * {@code keepOpen}: an activity recreated for a configuration change attaches again at once
   * and keeps the live connection.
   */
  public void detach(BleLink.Listener l, boolean keepOpen) {
    listeners.remove(l);
    if (listeners.isEmpty() && open && !keepOpen) {
      BleLink old = link;
      link = null;
      open = false;
      backend.close(old);
    }
  }

  public boolean isOpen() {
    return open;
  }

  public int listenerCount() {
    return listeners.size();
  }

  private List<BleLink.Listener> snapshot() {
    return new ArrayList<>(listeners);
  }

  @Override
  public void status(String s) {
    for (BleLink.Listener l : snapshot()) l.status(s);
  }

  /** The emergency flow's entry for band events; set once by {@link EmergencyCenter}. */
  void setSafetySink(SafetySink s) {
    safety = s;
  }

  void setPositionSink(PositionSink s) {
    position = s;
  }

  boolean takesPosition() {
    return link != null && link.takesPosition();
  }

  String connectedAddress() {
    return link == null ? null : link.connectedAddress();
  }

  void sendPosition(byte[] packet) {
    if (link != null) link.sendPosition(packet);
  }

  void forgetPosition() {
    if (link != null) link.forgetPosition();
  }

  @Override
  public void event(byte[] p) {
    int want = Protocol.locationWanted(p);
    if (want >= 0 && position != null) position.wanted(want == 1);
    SafetySink s = safety;
    if (s != null && p != null && p.length > 1 && EmergencyFlow.isSafetyEvent(p[1] & 255)) {
      BleLink l = link;
      long sinceStop =
          l == null ? Long.MAX_VALUE : l.msSinceStopWritten(android.os.SystemClock.elapsedRealtime());
      s.safetyEvent(p.clone(), sinceStop);
    }
    // Each listener gets its own copy: one must not see another's changes.
    for (BleLink.Listener l : snapshot()) l.event(p == null ? null : p.clone());
  }

  /** {@link BleLink#sendCallResult}; without a link the next one asks for it. */
  void sendCallResult() {
    if (link != null) link.sendCallResult();
  }

  @Override
  public void ready(boolean r) {
    if (position != null) position.linked(r);
    for (BleLink.Listener l : snapshot()) l.ready(r);
  }

  @Override
  public void found(BluetoothDevice d) {
    for (BleLink.Listener l : snapshot()) l.found(d);
  }
}
