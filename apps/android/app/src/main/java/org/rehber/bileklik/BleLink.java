package org.rehber.bileklik;

import android.annotation.SuppressLint;
import android.bluetooth.*;
import android.bluetooth.le.*;
import android.content.*;
import android.os.*;
import java.util.*;

/** All state is confined to the main looper. Only one GATT operation is in flight. */
@SuppressLint("MissingPermission")
public final class BleLink {
  public interface Listener {
    void status(String s);

    void event(byte[] p);

    void ready(boolean r);

    void found(BluetoothDevice d);
  }

  private final Context context;
  private final Listener listener;
  private final Handler h = new Handler(Looper.getMainLooper());
  private BluetoothGatt gatt;
  private BluetoothGattCharacteristic cmd, evt;
  private BluetoothLeScanner scanner;
  private boolean ready = false,
      busy = false,
      scanning = false,
      configuring = false,
      receiverRegistered = false;
  private int sequence = 0;
  private int lastSentOpcode = -1;
  /** elapsedRealtime of the last STOP/STOP_ALL written to the bracelet; MIN_VALUE when none. */
  private long lastStopWrittenAt = Long.MIN_VALUE;
  private long lastReceive = 0;
  private final ArrayDeque<byte[]> queue = new ArrayDeque<>();
  private final Runnable timeout =
      () -> fail("Bluetooth işlemi zaman aşımına uğradı. Yeniden bağlan.");
  private final BroadcastReceiver bonds =
      new BroadcastReceiver() {
        public void onReceive(Context c, Intent i) {
          BluetoothDevice d = i.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE);
          if (gatt == null || d == null || !d.equals(gatt.getDevice())) return;
          int state = i.getIntExtra(BluetoothDevice.EXTRA_BOND_STATE, 10);
          if (state == BluetoothDevice.BOND_BONDED) configure();
          else if (state == BluetoothDevice.BOND_NONE) fail("Eşleştirme tamamlanamadı.");
        }
      };

  public BleLink(Context c, Listener l) {
    context = c;
    listener = l;
    IntentFilter f = new IntentFilter(BluetoothDevice.ACTION_BOND_STATE_CHANGED);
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

  public void connect(BluetoothDevice d) {
    stopScan();
    disconnect();
    listener.status("Bağlanıyor. Sistem eşleştirme isteğini onayla.");
    gatt = d.connectGatt(context, false, callback, BluetoothDevice.TRANSPORT_LE);
    h.postDelayed(timeout, 30000);
  }

  /** Fast 1-tap reconnect to a previously paired wristband MAC address without a 15 s BLE scan. */
  public boolean connectAddress(String address) {
    if (address == null || address.trim().isEmpty()) return false;
    BluetoothManager manager = context.getSystemService(BluetoothManager.class);
    BluetoothAdapter a = manager == null ? null : manager.getAdapter();
    if (a == null || !a.isEnabled()) {
      listener.status("Telefonun Bluetooth özelliğini aç.");
      return false;
    }
    try {
      connect(a.getRemoteDevice(address.trim()));
      return true;
    } catch (IllegalArgumentException e) {
      listener.status("Kayıtlı bileklik adresi geçersiz. Yeniden tara.");
      return false;
    }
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
    BluetoothGattDescriptor d = evt == null ? null : evt.getDescriptor(Protocol.CCC);
    if (cmd == null || d == null) {
      fail("Bileklik yazılımı uyumsuz.");
      return;
    }
    configuring = true;
    gatt.setCharacteristicNotification(evt, true);
    d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
    if (!gatt.writeDescriptor(d)) fail("Bildirimler etkinleştirilemedi.");
  }

  private final BluetoothGattCallback callback =
      new BluetoothGattCallback() {
        @Override
        public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
          h.post(
              () -> {
                if (g != gatt) return;
                if (status != BluetoothGatt.GATT_SUCCESS
                    || state == BluetoothProfile.STATE_DISCONNECTED) {
                  fail("Bileklik bağlantısı kesildi. Yönlendirme durdu.");
                  return;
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
                if (g.getDevice().getBondState() != BluetoothDevice.BOND_BONDED) {
                  if (!g.getDevice().createBond()) fail("Eşleştirme başlatılamadı.");
                } else configure();
              });
        }

        @Override
        public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor d, int status) {
          h.post(
              () -> {
                if (g != gatt) return;
                if (status != 0) {
                  fail("Şifreli bildirim kurulamadı: " + status + "." + staleBondHint(status));
                  return;
                }
                h.removeCallbacks(timeout);
                configuring = false;
                ready = true;
                // Request minimum BLE connection interval (11.25-15 ms) for instant haptic cues.
                g.requestConnectionPriority(BluetoothGatt.CONNECTION_PRIORITY_HIGH);
                lastReceive = SystemClock.elapsedRealtime();
                listener.ready(true);
                listener.status(
                    "Bağlandı. İki bileklik düğmesini 1,5 saniye tutarak titreşimleri"
                        + " etkinleştir.");
                send(Protocol.HEARTBEAT);
              });
        }

        @Override
        public void onCharacteristicWrite(
            BluetoothGatt g, BluetoothGattCharacteristic c, int status) {
          h.post(
              () -> {
                if (g != gatt) return;
                h.removeCallbacks(timeout);
                busy = false;
                if (status != 0) {
                  fail("Bilekliğe veri gönderilemedi: " + status + "." + staleBondHint(status));
                  return;
                }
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
          listener.event(copy);
        });
  }

  public int lastSentOpcode() {
    return lastSentOpcode;
  }

  /**
   * Milliseconds since this phone last wrote STOP/STOP_ALL, or Long.MAX_VALUE if it never did.
   * The PoC firmware answers those with a STOPPED event that must not be mistaken for the
   * wearer pressing the physical STOP button.
   */
  public long msSinceStopWritten(long nowElapsedMs) {
    return lastStopWrittenAt == Long.MIN_VALUE ? Long.MAX_VALUE : nowElapsedMs - lastStopWrittenAt;
  }

  public void send(int opcode) {
    if (!ready) return;
    // Coalesce low-priority heartbeats and waiting ticks so they never overflow or starve cues.
    if ((opcode == Protocol.HEARTBEAT || opcode == Protocol.WAIT_TICK)
        && (busy || !queue.isEmpty())) {
      return;
    }
    if (opcode == Protocol.STOP || opcode == Protocol.STOP_ALL) {
      queue.clear();
    } else if (Protocol.isUrgentCommand(opcode) && queue.size() >= 3) {
      queue.clear();
    } else if (queue.size() >= 4) {
      // Drop stale non-urgent command instead of nuking the BLE connection.
      queue.pollFirst();
    }
    queue.add(Protocol.command(opcode, sequence++ & 255));
    pump();
  }

  private void pump() {
    if (!ready || busy || queue.isEmpty()) return;
    byte[] packet = queue.removeFirst();
    lastSentOpcode = packet.length >= 2 ? (packet[1] & 255) : -1;
    if (lastSentOpcode == Protocol.STOP || lastSentOpcode == Protocol.STOP_ALL) {
      lastStopWrittenAt = SystemClock.elapsedRealtime();
    }
    cmd.setValue(packet);
    cmd.setWriteType(BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT);
    busy = true;
    if (!gatt.writeCharacteristic(cmd)) {
      fail("Bluetooth yazma işlemi başlatılamadı.");
      return;
    }
    h.removeCallbacks(timeout);
    h.postDelayed(timeout, 4000);
  }

  /**
   * A bond kept on the phone after the bracelet was reset or re-flashed fails with an
   * authentication / encryption status. Apps cannot remove bonds, so tell the user how.
   */
  static String staleBondHint(int status) {
    return status == 5 || status == 15 || status == 137
        ? " Eski eşleştirme geçersiz olabilir: telefonun Bluetooth ayarlarında bilekliği unut, sonra yeniden bağlan."
        : "";
  }

  private void fail(String reason) {
    disconnect();
    listener.status(reason);
  }

  public void disconnect() {
    stopScan();
    h.removeCallbacks(timeout);
    queue.clear();
    ready = false;
    busy = false;
    configuring = false;
    cmd = null;
    evt = null;
    BluetoothGatt old = gatt;
    gatt = null;
    if (old != null) {
      old.disconnect();
      old.close();
    }
    listener.ready(false);
  }

  public void close() {
    disconnect();
    if (receiverRegistered) {
      receiverRegistered = false;
      try {
        context.unregisterReceiver(bonds);
      } catch (IllegalArgumentException ignored) {
      }
    }
  }
}
