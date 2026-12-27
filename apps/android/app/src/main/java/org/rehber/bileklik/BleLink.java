package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.bluetooth.*;
import android.bluetooth.le.*;
import android.content.*;
import android.os.*;
import java.util.*;

/**
 * All state is confined to the main looper. Only one GATT operation is in flight: the MTU
 * exchange after connecting, a command write, one first-setup frame (§3 of
 * docs/architecture/TELEFONSUZ_AJAN.md) or one position. Queued commands go first, then the end of the wristband's
 * call for help ({@link WristCall}), then pending setup frames, then the phone's position ({@link PositionLane}).
 */
@SuppressLint("MissingPermission")
public final class BleLink {
  public interface Listener {
    void status(String s);

    void event(byte[] p);

    void ready(boolean r);

    void found(BluetoothDevice d);
  }

  /** First-setup transfer outcome, on the main looper. Exactly one of the last two is called. */
  public interface SetupListener {
    /** Blob bytes the bracelet has acknowledged so far. */
    void setupProgress(int sentBytes, int totalBytes);

    /** {@code SETUP_RESULT} (event 16) result byte, a {@code SetupBlob.RESULT_*} code. */
    void setupResult(int code);

    /** The transfer ended without a result; {@code reason} is speakable Turkish. */
    void setupFailed(String reason);
  }

  private static final long PAIRING_TIMEOUT_MS = 30000, MTU_TIMEOUT_MS = 3000, SETUP_WRITE_TIMEOUT_MS = 8000,
      SETUP_RESULT_TIMEOUT_MS = 15000;
  // After "saved" the bracelet tries Wi-Fi (up to 45 s) and the server (up to 50 s), then sends one more
  // SETUP_RESULT (16..25). The listener is kept that long for it.
  private static final long LINK_RESULT_TIMEOUT_MS = 110000;
  /**
   * A wristband that was waited for connects while the phone sleeps: awake for the pairing check and,
   * if that fails, until the pulse waits again ({@link BandPresence#shouldWait}).
   */
  static final long AWAKE_MS = 40_000L;

  /**
   * After its SOS or confirmed fall the wristband says "telefona gönderildi" only when the phone has written
   * something since: nothing within 300 ms counts, and after 6.5 s it says that nobody has it
   * (firmware/poc/PocRuntime.h, kPhoneSosGapMs and kPhoneSosWaitMs). Off screen no pulse runs, so the link itself
   * answers, twice in case one write is lost.
   */
  static final long[] CALL_ANSWERS_MS = {500, 2000};

  private final Context context;
  private final Listener listener;
  private final WristCall call;
  private final Handler h = new Handler(Looper.getMainLooper());
  private BluetoothGatt gatt;
  private BluetoothGattCharacteristic cmd, evt, setup, loc;
  private BluetoothLeScanner scanner;
  private boolean ready = false,
      busy = false,
      scanning = false,
      configuring = false,
      receiverRegistered = false,
      mtuPending = false;
  /** {@link #gatt} comes from {@link #awaitAddress}; written on the main looper, also read by Android's callback. */
  private volatile boolean awaited = false;
  /** … and the wristband has not come yet. */
  private boolean waiting = false;
  /** elapsedRealtime when a wristband that was waited for came last; 0 when none did. */
  private long cameAt = 0;
  private final PowerManager.WakeLock awake;
  private final PositionLane position = new PositionLane();
  private final BandRest rest = new BandRest();
  private int mtu = SetupBlob.DEFAULT_MTU;
  private int sequence = 0;
  private int lastSentOpcode = -1;
  /** The command that is being written, -1 when none is. */
  private int writing = -1;
  /** elapsedRealtime of the last STOP/STOP_ALL written to the bracelet; MIN_VALUE when none. */
  private final StopEcho stopEcho = new StopEcho();
  private final ProfileSync profileSync = new ProfileSync();
  private long lastReceive = 0;
  /** Last RSSI read for the diagnostics readout; Integer.MIN_VALUE until one arrives. */
  private int lastRssi = Integer.MIN_VALUE;
  private final ArrayDeque<byte[]> queue = new ArrayDeque<>();
  // First-setup transfer. The blob is split once the MTU is known; frames hold secrets and are
  // zeroed as soon as the stack has acknowledged them or the transfer ends.
  private SetupListener setupListener;
  private SetupListener linkListener;
  private final Runnable linkTimeout = () -> linkListener = null;
  private byte[] setupBlob, setupInFlight;
  private final ArrayDeque<byte[]> setupFrames = new ArrayDeque<>();
  private int setupSent, setupTotal;
  private boolean awaitingSetupResult = false;
  private final Runnable timeout =
      () -> fail("Bluetooth işlemi zaman aşımına uğradı. Yeniden bağlan.");
  /** A phone that never answers the MTU request keeps the default MTU and 17-byte DATA. */
  private final Runnable mtuTimeout =
      () -> {
        if (!mtuPending) return;
        mtuPending = false;
        busy = false;
        pump();
      };
  private final Runnable setupResultTimeout = this::setupResultTimedOut;
  private final Runnable callAnswer = this::answerCall;
  /** Every write to the wristband passes here; used only while {@link #gatt} is there. */
  private final BondGate bond =
      new BondGate(
          new BondGate.Phone() {
            @Override
            public int bondState() {
              return gatt.getDevice().getBondState();
            }

            @Override
            public boolean createBond() {
              return gatt.getDevice().createBond();
            }
          });
  private final BroadcastReceiver bonds =
      new BroadcastReceiver() {
        public void onReceive(Context c, Intent i) {
          if (BluetoothAdapter.ACTION_STATE_CHANGED.equals(i.getAction())) {
            // Android forgets a waiting connection without a word when Bluetooth goes off; the pulse waits again.
            if (i.getIntExtra(BluetoothAdapter.EXTRA_STATE, 0) != BluetoothAdapter.STATE_ON) stopWaiting();
            return;
          }
          BluetoothDevice d = i.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
          if (gatt == null || d == null || !d.equals(gatt.getDevice())) return;
          int state = i.getIntExtra(BluetoothDevice.EXTRA_BOND_STATE, 10);
          if (state == BluetoothDevice.BOND_BONDED) bond.bonded();
          else if (state == BluetoothDevice.BOND_NONE && d.getBondState() == state) // not old news
            fail("Eşleştirme tamamlanamadı.");
        }
      };

  BleLink(Context c, Listener l, WristCall w) {
    context = c;
    listener = l;
    call = w;
    PowerManager pm = c.getSystemService(PowerManager.class);
    awake = pm == null ? null : pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "rehber:bileklik-geliyor");
    if (awake != null) awake.setReferenceCounted(false);
    IntentFilter f = new IntentFilter(BluetoothDevice.ACTION_BOND_STATE_CHANGED);
    f.addAction(BluetoothAdapter.ACTION_STATE_CHANGED);
    if (Build.VERSION.SDK_INT >= 33) c.registerReceiver(bonds, f, Context.RECEIVER_EXPORTED);
    else c.registerReceiver(bonds, f);
    receiverRegistered = true;
  }

  public boolean isReady() {
    return ready;
  }

  public long lastReceive() {
    return lastReceive;
  }

  /** Negotiated ATT MTU (23 until the exchange after connecting finishes). */
  public int mtu() {
    return mtu;
  }

  /** True when the connected bracelet exposes the first-setup characteristic. */
  public boolean supportsSetup() {
    return ready && setup != null;
  }

  public boolean setupActive() {
    return setupListener != null;
  }

  public void scan() {
    disconnect();
    BluetoothManager manager = context.getSystemService(BluetoothManager.class);
    BluetoothAdapter a = manager == null ? null : manager.getAdapter();
    if (a == null || !a.isEnabled()) {
      listener.status("Telefonun Bluetooth özelliğini aç.");
      return;
    }
    scanner = a.getBluetoothLeScanner();
    if (scanner == null) {
      listener.status("Bluetooth taraması başlatılamadı.");
      return;
    }
    scanning = true;
    scanner.startScan(
        Collections.singletonList(
            new ScanFilter.Builder().setServiceUuid(new ParcelUuid(Protocol.SERVICE)).build()),
        new ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build(),
        scanCallback);
    listener.status("Bileklik aranıyor. Listeden kendi bilekliğini seç.");
    h.postDelayed(stopScanTask, 15000);
  }

  private void scanFinished() {
    stopScan();
    listener.status("Tarama tamamlandı. Bulunan bilekliği seç veya yeniden tara.");
  }

  private final Runnable stopScanTask = this::scanFinished;
  private final ScanCallback scanCallback =
      new ScanCallback() {
        @Override
        public void onScanResult(int t, ScanResult r) {
          h.post(
              () -> {
                if (scanning) listener.found(r.getDevice());
              });
        }

        @Override
        public void onScanFailed(int e) {
          h.post(
              () -> {
                stopScan();
                listener.status("Bluetooth tarama hatası: " + e);
              });
        }
      };

  public void stopScan() {
    h.removeCallbacks(stopScanTask);
    if (scanning && scanner != null) {
      try {
        scanner.stopScan(scanCallback);
      } catch (SecurityException ignored) {
      }
    }
    scanning = false;
  }

  /** Android 12+: connecting needs "Yakındaki cihazlar" (BLUETOOTH_CONNECT). */
  private boolean mayConnect() {
    return Build.VERSION.SDK_INT < 31
        || context.checkSelfPermission(android.Manifest.permission.BLUETOOTH_CONNECT)
            == android.content.pm.PackageManager.PERMISSION_GRANTED;
  }

  private static final String NO_CONNECT_PERMISSION =
      "Yakındaki cihazlar izni yok; bilekliğe bağlanılamadı. İzni uygulama ayarlarından aç.";

  public void connect(BluetoothDevice d) {
    stopScan();
    disconnect();
    if (!mayConnect()) {
      listener.status(NO_CONNECT_PERMISSION);
      return;
    }
    listener.status("Bağlanıyor. Sistem eşleştirme isteğini onayla.");
    try {
      gatt = d.connectGatt(context, false, callback, BluetoothDevice.TRANSPORT_LE);
    } catch (SecurityException e) {
      // The permission was withdrawn between the check and the call (background reconnects).
      gatt = null;
      listener.status(NO_CONNECT_PERMISSION);
      return;
    }
    h.postDelayed(timeout, PAIRING_TIMEOUT_MS);
  }

  /** Fast 1-tap reconnect to a previously paired wristband MAC address without a 15 s BLE scan. */
  public boolean connectAddress(String address) {
    if (address == null || address.trim().isEmpty()) return false;
    BluetoothManager manager = context.getSystemService(BluetoothManager.class);
    BluetoothAdapter a = manager == null ? null : manager.getAdapter();
    if (!mayConnect()) {
      listener.status(NO_CONNECT_PERMISSION);
      return false;
    }
    try {
      if (a == null || !a.isEnabled()) {
        listener.status("Telefonun Bluetooth özelliğini aç.");
        return false;
      }
      connect(a.getRemoteDevice(address.trim()));
      return gatt != null;
    } catch (IllegalArgumentException e) {
      listener.status("Kayıtlı bileklik adresi geçersiz. Yeniden tara.");
      return false;
    } catch (SecurityException e) {
      listener.status(NO_CONNECT_PERMISSION);
      return false;
    }
  }

  /**
   * Waits for a paired wristband that switches its Bluetooth on only for a walk: one pending
   * connection that Android's Bluetooth completes by itself when the wristband advertises, also while
   * the phone sleeps. No scan, no time limit and no status text; false when it cannot begin.
   */
  public boolean awaitAddress(String address) {
    if (gatt != null || scanning || !mayConnect() || CompanionPairing.normalize(address) == null) return false;
    BluetoothManager manager = context.getSystemService(BluetoothManager.class);
    BluetoothAdapter a = manager == null ? null : manager.getAdapter();
    try {
      if (a == null || !a.isEnabled()) return false;
      BluetoothDevice d = a.getRemoteDevice(CompanionPairing.normalize(address));
      if (d.getBondState() != BluetoothDevice.BOND_BONDED) return false;
      awaited = waiting = true;
      gatt = d.connectGatt(context, true, callback, BluetoothDevice.TRANSPORT_LE);
    } catch (SecurityException e) {
      gatt = null; // the permission was withdrawn meanwhile
    }
    if (gatt == null) awaited = waiting = false;
    return gatt != null;
  }

  /** Linked, connecting, waiting for a wristband or scanning: nothing else may begin by itself. */
  public boolean isBusy() {
    return gatt != null || scanning;
  }

  /** Since a wristband that was waited for came last, whatever became of it; Long.MAX_VALUE when none did. */
  public long msSinceItCame() {
    return cameAt == 0 ? Long.MAX_VALUE : SystemClock.elapsedRealtime() - cameAt;
  }

  /** This wristband may go silent now, see {@link BandRest}. */
  public boolean rests() {
    return ready && rest.resting(SystemClock.elapsedRealtime());
  }

  /** Background mode is over: a wristband that has not come yet is not waited for any more. */
  public void stopWaiting() {
    if (waiting) disconnect();
  }

  public String connectedAddress() {
    return gatt != null && gatt.getDevice() != null ? gatt.getDevice().getAddress() : null;
  }

  private void configure() {
    if (gatt == null || configuring) return;
    BluetoothGattService s = gatt.getService(Protocol.SERVICE);
    if (s == null) {
      fail("Bileklik servisi bulunamadı.");
      return;
    }
    cmd = s.getCharacteristic(Protocol.CMD);
    evt = s.getCharacteristic(Protocol.EVENT);
    // Optional: older firmware has no SETUP characteristic and keeps working for commands.
    setup = s.getCharacteristic(Protocol.SETUP);
    // Optional too: only a wristband without a receiver takes the phone's position.
    // Known before the events are on: its first request may overtake Android's answer to that.
    loc = s.getCharacteristic(Protocol.LOC);
    rest.linked(loc != null);
    if (cmd == null || evt == null || evt.getDescriptor(Protocol.CCC) == null) {
      fail("Bileklik yazılımı uyumsuz.");
      return;
    }
    configuring = true;
    gatt.setCharacteristicNotification(evt, true);
    enableEvents();
  }

  private void enableEvents() {
    BluetoothGattDescriptor d = evt.getDescriptor(Protocol.CCC);
    bond.sending(this::enableEvents);
    d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
    if (!gatt.writeDescriptor(d)) fail("Bildirimler etkinleştirilemedi.");
  }

  /** The wristband refused a write because the link is not encrypted, and it goes once more. */
  private boolean repeated(int status) {
    if (!bond.refused(status)) return false;
    if (bond.waiting()) {
      h.removeCallbacks(timeout);
      h.postDelayed(timeout, PAIRING_TIMEOUT_MS);
      listener.status("Bileklik eşleştirme istiyor. Sistem eşleştirme isteğini onayla.");
    }
    return true;
  }

  private final BluetoothGattCallback callback =
      new BluetoothGattCallback() {
        @Override
        public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
          // Here, not after the post: the phone may fall asleep again in between.
          if (awaited && state == BluetoothProfile.STATE_CONNECTED && awake != null) awake.acquire(AWAKE_MS);
          h.post(
              () -> {
                if (g != gatt) return;
                if (status != BluetoothGatt.GATT_SUCCESS
                    || state == BluetoothProfile.STATE_DISCONNECTED) {
                  if (ready && rest.normalEnd(status, SystemClock.elapsedRealtime())) fail(BandRest.CLOSED);
                  else if (!ready && awaited) fail(BandRest.NOT_REACHED);
                  else fail("Bileklik bağlantısı kesildi. Yönlendirme durdu.");
                  return;
                }
                if (waiting) {
                  waiting = false;
                  cameAt = SystemClock.elapsedRealtime();
                  h.postDelayed(timeout, PAIRING_TIMEOUT_MS);
                }
                if (state == BluetoothProfile.STATE_CONNECTED && !g.discoverServices())
                  fail("Servisler okunamadı.");
              });
        }

        @Override
        public void onServicesDiscovered(BluetoothGatt g, int status) {
          h.post(
              () -> {
                if (g != gatt) return;
                if (status != 0) {
                  fail("Servisler okunamadı.");
                  return;
                }
                if (!bond.whenPaired(BleLink.this::configure)) fail("Eşleştirme başlatılamadı.");
              });
        }

        @Override
        public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int status) {
          h.post(
              () -> {
                if (g != gatt) return;
                if (status != 0) {
                  if (repeated(status)) return;
                  fail("Şifreli bildirim kurulamadı: " + status + "." + staleBondHint(status));
                  return;
                }
                bond.accepted();
                h.removeCallbacks(timeout);
                configuring = false;
                ready = true;
                call.linkBack(SystemClock.elapsedRealtime());
                // Request minimum BLE connection interval (11.25-15 ms) for instant haptic cues.
                g.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH);
                lastReceive = SystemClock.elapsedRealtime();
                // Larger MTU lets a setup DATA frame carry 240 bytes; commands queued meanwhile
                // wait for the exchange (one GATT operation in flight).
                requestMtu(g);
                listener.ready(true);
                listener.status(
                    "Bağlandı. İki bileklik düğmesini 1,5 saniye tutarak titreşimleri"
                        + " etkinleştir.");
                send(Protocol.HEARTBEAT);
              });
        }

        @Override
        public void onReadRemoteRssi(BluetoothGatt g, int rssi, int status) {
          h.post(
              () -> {
                if (g == gatt && status == BluetoothGatt.GATT_SUCCESS) lastRssi = rssi;
              });
        }

        @Override
        public void onMtuChanged(BluetoothGatt g, int newMtu, int status) {
          h.post(
              () -> {
                if (g != gatt) return;
                if (status == BluetoothGatt.GATT_SUCCESS)
                  mtu = Math.max(SetupBlob.DEFAULT_MTU, newMtu);
                if (!mtuPending) return;
                h.removeCallbacks(mtuTimeout);
                mtuPending = false;
                busy = false;
                pump();
              });
        }

        @Override
        public void onCharacteristicWrite(
            BluetoothGatt g, BluetoothGattCharacteristic c, int status) {
          boolean setupWrite = c != null && Protocol.SETUP.equals(c.getUuid());
          boolean positionWrite = c != null && Protocol.LOC.equals(c.getUuid());
          h.post(
              () -> {
                if (g != gatt) return;
                // A setup that was cancelled meanwhile is not repeated: its frames hold passwords.
                // Nor is a position: the next one is better, and the next heartbeat asks for the pairing.
                boolean wanted = setupWrite ? setupListener != null : !positionWrite;
                if (status != 0 && wanted && repeated(status)) return;
                bond.accepted();
                h.removeCallbacks(timeout);
                busy = false;
                byte[] frame = setupWrite ? setupInFlight : null;
                if (setupWrite) setupInFlight = null;
                int command = writing;
                writing = -1;
                if (positionWrite) {
                  position.done(); // refused or not: it is not worth the link
                  pump();
                  return;
                }
                if (status != 0) {
                  if (setupWrite) {
                    // Keep the link: commands still work; the user can retry the setup.
                    wipe(frame);
                    endSetup(
                        "Ayarlar bilekliğe yazılamadı: " + status + "." + staleBondHint(status));
                    pump();
                    return;
                  }
                  fail("Bilekliğe veri gönderilemedi: " + status + "." + staleBondHint(status));
                  return;
                }
                if (frame != null) setupFrameWritten(frame);
                call.written(command);
                pump();
              });
        }

        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c) {
          receive(g, c.getValue());
        }

        @Override
        public void onCharacteristicChanged(
            BluetoothGatt g, BluetoothGattCharacteristic c, byte[] value) {
          receive(g, value);
        }
      };

  private void receive(BluetoothGatt g, byte[] p) {
    if (p == null) return;
    byte[] copy = p.clone();
    h.post(
        () -> {
          if (g != gatt || !Protocol.validEvent(copy)) return;
          lastReceive = SystemClock.elapsedRealtime();
          stopEcho.received(copy);
          profileSync.received(copy, lastReceive);
          rest.received(copy, lastReceive);
          if ((copy[1] & 255) == Protocol.EVT_FALL_SUSPECTED) call.newAlarm();
          // Every packet, also one that is repeated during a countdown: whoever listens decides about that.
          if (EmergencyFlow.startsEmergency(copy[1] & 255))
            for (long ms : CALL_ANSWERS_MS) h.postDelayed(callAnswer, ms);
          if ((copy[1] & 255) == Protocol.EVT_SETUP_RESULT) setupResultReceived(copy[6] & 255);
          listener.event(copy);
        });
  }

  /** The heartbeat changes nothing on the wristband. Not {@link #send}: that one drops it while a write is in flight. */
  private void answerCall() {
    if (!ready || !queue.isEmpty()) return; // a command that waits goes out after the call and is an answer too
    queue.add(Protocol.command(Protocol.HEARTBEAT, sequence++ & 255));
    pump();
  }

  /** Asks the radio for the signal strength; the answer shows up in {@link #lastRssi()}. */
  public boolean requestRssi() {
    return ready && gatt != null && gatt.readRemoteRssi();
  }

  /** dBm of the last RSSI read on this connection, or Integer.MIN_VALUE when unknown. */
  public int lastRssi() {
    return ready ? lastRssi : Integer.MIN_VALUE;
  }

  /**
   * Drops every reference to a setup screen that is closing: a running transfer is aborted and
   * the late link-check result is no longer delivered to it. The connection itself stays (the
   * link is shared through {@link LinkHub}).
   */
  public void releaseSetupListener(SetupListener l) {
    if (l == null) return;
    if (setupListener == l) abortSetup();
    if (linkListener == l) {
      linkListener = null;
      h.removeCallbacks(linkTimeout);
    }
  }

  /** Lives as long as the connection, longer than the screen that sends the profile. */
  ProfileSync profileSync() {
    return profileSync;
  }

  public int lastSentOpcode() {
    return lastSentOpcode;
  }

  /**
   * Milliseconds since this phone wrote a stop that the wristband has not acknowledged yet, or
   * Long.MAX_VALUE when there is none. Until then a STOPPED event may be the answer to it and must
   * not be mistaken for the wearer pressing the physical STOP button ({@link StopEcho}).
   */
  public long msSinceStopWritten(long nowElapsedMs) {
    return stopEcho.msOpen(nowElapsedMs);
  }

  public void send(int opcode) {
    if (!ready) return;
    // Coalesce low-priority heartbeats and waiting ticks so they never overflow or starve cues.
    if ((opcode == Protocol.HEARTBEAT || opcode == Protocol.WAIT_TICK)
        && position.leaveOut(busy, !queue.isEmpty())) {
      return;
    }
    if (opcode == Protocol.STOP || opcode == Protocol.STOP_ALL) {
      // The end of a route does not take back a STOP_ALL that waits.
      for (byte[] waiting : queue) if (waiting[1] == Protocol.STOP_ALL) opcode = Protocol.STOP_ALL;
      queue.clear();
      // One is on its way, for example for a cancelled call: a second would cut off what the wristband says about it.
      if (writing == Protocol.STOP_ALL) return;
    } else if (Protocol.isUrgentCommand(opcode) && queue.size() >= 3) {
      queue.clear();
    } else if (queue.size() >= 4) {
      // Drop stale non-urgent command instead of nuking the BLE connection.
      queue.pollFirst();
    }
    queue.add(Protocol.command(opcode, sequence++ & 255));
    pump();
  }

  /** {@link WristCall} has something to write: now, after what is being written, or when the link is back. */
  void sendCallResult() {
    pump();
  }

  /** True when the wristband can take the phone's position. */
  boolean takesPosition() {
    return loc != null;
  }

  /** Writes {@link Protocol#position} when nothing else is left to write; a newer one takes its place. */
  void sendPosition(byte[] packet) {
    if (!takesPosition()) return;
    position.offer(packet);
    pump();
  }

  void forgetPosition() {
    position.forget();
  }

  private void requestMtu(BluetoothGatt g) {
    mtu = SetupBlob.DEFAULT_MTU;
    if (!g.requestMtu(SetupBlob.REQUESTED_MTU)) return;
    mtuPending = true;
    busy = true;
    h.postDelayed(mtuTimeout, MTU_TIMEOUT_MS);
  }

  /**
   * Starts a first-setup transfer of a {@link SetupBlob} blob: BEGIN, DATA…, COMMIT, each a
   * write with response on the SETUP characteristic, then waits for {@code SETUP_RESULT}.
   *
   * @return null when started, otherwise a speakable Turkish reason (no callback follows).
   */
  public String sendSetup(byte[] blob, SetupListener l) {
    if (!ready || gatt == null) return "Bileklik bağlı değil. Önce bilekliğe bağlan.";
    if (setup == null)
      return "Bu bilekliğin yazılımı telefonla kurulumu desteklemiyor. Bileklik yazılımını güncelle.";
    if (setupListener != null) return "Ayarlar zaten gönderiliyor. Bitmesini bekle.";
    if (l == null || blob == null || blob.length < SetupBlob.MIN_BYTES
        || blob.length > SetupBlob.MAX_BYTES) return "Kurulum verisi geçersiz.";
    setupListener = l;
    setupBlob = blob.clone();
    setupSent = 0;
    setupTotal = blob.length;
    pump();
    return null;
  }

  /** Cancels a running setup without a callback; the bracelet drops its partial copy (ABORT). */
  public void abortSetup() {
    boolean active = setupListener != null;
    clearSetup();
    if (active) queueSetupAbort();
  }

  private void queueSetupAbort() {
    if (!ready || setup == null) return;
    setupFrames.add(SetupBlob.abort());
    pump();
  }

  private void setupFrameWritten(byte[] frame) {
    int type = frame.length > 0 ? frame[0] : -1;
    wipe(frame);
    SetupListener l = setupListener;
    if (l == null) return;
    if (type == SetupBlob.FRAME_DATA) {
      setupSent += frame.length - SetupBlob.DATA_HEADER;
      l.setupProgress(setupSent, setupTotal);
    } else if (type == SetupBlob.FRAME_COMMIT) {
      awaitingSetupResult = true;
      h.removeCallbacks(setupResultTimeout);
      h.postDelayed(setupResultTimeout, SETUP_RESULT_TIMEOUT_MS);
    }
  }

  /** The bracelet may also answer early (sequence error, too large) before COMMIT. */
  private void setupResultReceived(int code) {
    if (SetupBlob.isLinkResult(code)) {   // the link check after a saved setup
      SetupListener l = linkListener;
      linkListener = null;
      h.removeCallbacks(linkTimeout);
      if (l != null) l.setupResult(code);
      return;
    }
    SetupListener l = clearSetup();
    if (l != null && code == SetupBlob.RESULT_SAVED) {
      linkListener = l;
      h.removeCallbacks(linkTimeout);
      h.postDelayed(linkTimeout, LINK_RESULT_TIMEOUT_MS);
    }
    if (l != null) l.setupResult(code);
  }

  private void setupResultTimedOut() {
    if (!awaitingSetupResult) return;
    SetupListener l = clearSetup();
    queueSetupAbort();
    if (l != null)
      l.setupFailed(
          "Bileklikten kurulum sonucu gelmedi. Kurulum penceresinin açık olduğundan emin ol ve"
              + " yeniden gönder.");
  }

  /** Ends the transfer and reports {@code reason} to its listener, if any. */
  private void endSetup(String reason) {
    SetupListener l = clearSetup();
    if (l != null) l.setupFailed(reason);
  }

  /** Forgets the transfer and zeroes unsent frames; returns the listener it had. */
  private SetupListener clearSetup() {
    SetupListener l = setupListener;
    setupListener = null;
    awaitingSetupResult = false;
    h.removeCallbacks(setupResultTimeout);
    wipe(setupBlob);
    setupBlob = null;
    for (byte[] f : setupFrames) wipe(f);
    setupFrames.clear();
    return l;
  }

  private static void wipe(byte[] b) {
    if (b != null) Arrays.fill(b, (byte) 0);
  }

  private void pump() {
    if (!ready || busy || gatt == null) return;
    byte[] packet = nextCommand();
    if (packet == null) {
      if (!pumpSetup()) pumpPosition();
      return;
    }
    lastSentOpcode = writing = packet[1] & 255;
    stopEcho.written(packet, SystemClock.elapsedRealtime());
    profileSync.written(packet);
    write(cmd, packet, 4000);
  }

  private byte[] nextCommand() {
    if (!queue.isEmpty()) return queue.removeFirst();
    int opcode = call.next(SystemClock.elapsedRealtime());
    return opcode == 0 ? null : Protocol.command(opcode, sequence++ & 255);
  }

  private void write(BluetoothGattCharacteristic c, byte[] value, long answerMs) {
    bond.sending(() -> write(c, value, answerMs));
    c.setValue(value);
    c.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
    busy = true;
    if (!gatt.writeCharacteristic(c)) {
      if (c == loc) {
        position.done();
        busy = false;
        return;
      }
      fail("Bluetooth yazma işlemi başlatılamadı.");
      return;
    }
    h.removeCallbacks(timeout);
    h.postDelayed(timeout, answerMs);
  }

  private void pumpPosition() {
    byte[] packet = position.next();
    if (packet != null) write(loc, packet, 4000);
  }

  /** False when no setup frame is left. */
  private boolean pumpSetup() {
    if (setup == null) return false;
    if (setupBlob != null) {
      // Split only now: the MTU exchange has finished (or timed out) because busy was clear.
      setupFrames.addAll(SetupBlob.frames(setupBlob, SetupBlob.dataPayloadForMtu(mtu)));
      wipe(setupBlob);
      setupBlob = null;
    }
    byte[] frame = setupFrames.pollFirst();
    if (frame == null) return false;
    setupInFlight = frame;
    write(setup, frame, SETUP_WRITE_TIMEOUT_MS);
    return true;
  }

  /**
   * A bond kept on the phone after the bracelet was reset or re-flashed fails with an
   * authentication / encryption status. Apps cannot remove bonds, so tell the user how.
   */
  static String staleBondHint(int status) {
    return BondGate.asksForPairing(status)
        ? " Eski eşleştirme geçersiz olabilir: telefonun Bluetooth ayarlarında bilekliği unut, sonra yeniden bağlan."
        : "";
  }

  private void fail(String reason) {
    disconnect(reason);
    listener.status(reason);
  }

  public void disconnect() {
    disconnect(null);
  }

  private void disconnect(String reason) {
    stopScan();
    h.removeCallbacks(timeout);
    h.removeCallbacks(mtuTimeout);
    h.removeCallbacks(callAnswer);
    bond.reset();
    queue.clear();
    position.forget();
    position.done();
    awaited = waiting = false;
    // Once COMMIT has left the phone the bracelet may already have saved.
    boolean committed =
        awaitingSetupResult
            || (setupListener != null
                && setupInFlight != null
                && setupInFlight.length > 0
                && setupInFlight[0] == SetupBlob.FRAME_COMMIT);
    SetupListener pendingSetup = clearSetup();
    linkListener = null;
    h.removeCallbacks(linkTimeout);
    wipe(setupInFlight);
    setupInFlight = null;
    ready = false;
    busy = false;
    writing = -1;
    configuring = false;
    mtuPending = false;
    mtu = SetupBlob.DEFAULT_MTU;
    lastRssi = Integer.MIN_VALUE;
    cmd = null;
    evt = null;
    setup = null;
    loc = null;
    BluetoothGatt old = gatt;
    gatt = null;
    if (old != null) {
      old.disconnect();
      old.close();
    }
    listener.ready(false);
    if (pendingSetup != null)
      pendingSetup.setupFailed(
          committed
              ? "Bağlantı, bileklik sonucu bildirmeden kesildi. Ayarlar kaydedilmiş olabilir;"
                  + " emin olmak için yeniden gönder."
              : (reason != null ? reason + " " : "Bağlantı kesildi. ")
                  + "Ayarlar bilekliğe ulaşmadı.");
  }

  public void close() {
    disconnect();
    if (awake != null && awake.isHeld()) awake.release();
    if (receiverRegistered) {
      receiverRegistered = false;
      try {
        context.unregisterReceiver(bonds);
      } catch (IllegalArgumentException ignored) {
      }
    }
  }
}
