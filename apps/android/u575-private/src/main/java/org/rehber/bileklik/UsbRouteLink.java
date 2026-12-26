package org.rehber.bileklik;

import android.app.PendingIntent;
import android.content.*;
import android.hardware.usb.*;
import android.os.*;
import java.io.IOException;
import java.util.*;
import java.util.concurrent.*;

/** Explicit user-selected private in-house U575 CDC port; never sends modem AT commands. */
public final class UsbRouteLink {
  public interface Listener { void status(String text); }
  private final Context context;
  private final UsbManager manager;
  private final Listener listener;
  private final Handler main = new Handler(Looper.getMainLooper());
  private final ExecutorService worker = Executors.newSingleThreadExecutor();
  private final String action;
  private UsbDevice pending;
  private PendingIntent permission;
  private Job active;
  private boolean closed;
  private int requestId;

  public UsbRouteLink(Context context, Listener listener) {
    this.context = context; this.listener = listener;
    manager = context.getSystemService(UsbManager.class);
    action = context.getPackageName() + ".USB_ROUTE_PERMISSION";
    IntentFilter filter = new IntentFilter(action);
    // Before Android 13 the platform has no such flag; ContextCompat then asks senders for a permission only this app holds.
    androidx.core.content.ContextCompat.registerReceiver(
        context, receiver, filter, androidx.core.content.ContextCompat.RECEIVER_NOT_EXPORTED);
  }
  public List<UsbDevice> devices() {
    List<UsbDevice> result = new ArrayList<>();
    if (manager != null) for (UsbDevice d : manager.getDeviceList().values())
      if (UsbDeviceProfile.accepts(d.getVendorId(), d.getProductId()) && interfaces(d) != null) result.add(d);
    result.sort(Comparator.comparing(UsbDevice::getDeviceName));
    return result;
  }
  private static UsbInterface[] interfaces(UsbDevice device) {
    UsbInterface control = null, data = null;
    for (int i = 0; i < device.getInterfaceCount(); i++) {
      UsbInterface f = device.getInterface(i);
      if (f.getInterfaceClass() == UsbConstants.USB_CLASS_COMM && f.getInterfaceSubclass() == 2) {
        if (control != null) return null; control = f;
      }
      if (f.getInterfaceClass() == UsbConstants.USB_CLASS_CDC_DATA) {
        if (data != null) return null; data = f;
      }
    }
    if (control == null || data == null) return null;
    return new UsbInterface[] {control, data};
  }
  private final BroadcastReceiver receiver = new BroadcastReceiver() {
    @Override public void onReceive(Context context, Intent intent) {
      if (closed || !action.equals(intent.getAction()) || pending == null) return;
      // The answer names no device: an immutable PendingIntent takes no extras from Android.
      UsbDevice device = pending;
      pending = null; permission = null;
      listener.status(manager.hasPermission(device)
        ? "USB izni verildi. READ düğmesini basılı tut ve aktarım düğmesine yeniden bas."
        : "USB izni verilmedi; veri aktarılmadı.");
    }
  };
  public void send(UsbDevice device, byte[] route) { send(device, route, false); }
  public void sendSettings(UsbDevice device, byte[] settings) { listener.status("Bu rota prototipinde hücresel ayar aktarımı henüz yok."); }
  private void send(UsbDevice device, byte[] route, boolean settings) {
    if (closed || active != null) { listener.status("Bir USB işlemi zaten sürüyor."); return; }
    cancelPermission(); // asked before and never answered: asked again below
    if (!devices().contains(device)) { listener.status("Uyumlu bileklik USB bağlantısı bulunamadı."); return; }
    if (!manager.hasPermission(device)) {
      pending = device;
      permission = PendingIntent.getBroadcast(context, ++requestId,
        new Intent(action).setPackage(context.getPackageName()), PendingIntent.FLAG_IMMUTABLE);
      listener.status("Android USB iznini onayla. Ardından READ düğmesini basılı tutarak aktarım düğmesine yeniden bas.");
      try { manager.requestPermission(device, permission); }
      catch (RuntimeException e) { cancel(); listener.status("USB izni istenemedi; bağlantıyı kontrol et."); }
      return; // Permission never starts an upload or stores a queued route.
    }
    byte[] copy = route.clone();
    Job job = new Job(); active = job;
    listener.status((settings ? "Ayarlar" : "Rota") + " kaydediliyor. READ düğmesini basılı tut; STOP serbest kalmalı.");
    worker.execute(() -> {
      String result;
      try {
        transfer(job, device, copy, settings);
        result = settings ? "Ayar kaydı bileklikte geri okunarak doğrulandı. READ düğmesini bırak. Hat, internet ve yazı okuma bağlantısı henüz sınanmadı." : "Rota bilekliğe kaydedildi ve geri okunarak doğrulandı. READ düğmesini bırak. Kabloyu çıkardıktan sonra READ düğmesini en az 3 saniye tutarak başlatabilirsin. STOP durdurur.";
      } catch (IOException | RuntimeException e) {
        result = "Kayıt tamamlandı diye kabul etme. " + (e instanceof IOException ? e.getMessage() : "USB bağlantısı kesildi veya açılamadı.") + " READ düğmesini bırak; aktarımı yeniden başlatmadan önce durumu kontrol et.";
      } finally { job.close(); Arrays.fill(copy, (byte) 0); }
      final String text = result;
      main.post(() -> {
        if (active != job) return;
        active = null;
        if (!closed) listener.status(job.cancelled ? "Aktarım iptal edildi; kayıt sonucu doğrulanmadı. READ düğmesini bırak." : text);
      });
    });
  }
  private void transfer(Job job, UsbDevice device, byte[] route, boolean settings) throws IOException {
    UsbInterface[] pair = interfaces(device);
    if (pair == null) throw new IOException("USB seri arayüzü uyumsuz.");
    UsbEndpoint input = null, output = null;
    for (int i = 0; i < pair[1].getEndpointCount(); i++) {
      UsbEndpoint ep = pair[1].getEndpoint(i);
      if (ep.getType() != UsbConstants.USB_ENDPOINT_XFER_BULK) continue;
      if (ep.getDirection() == UsbConstants.USB_DIR_IN) { if (input != null) throw new IOException("USB girişi belirsiz."); input = ep; }
      else { if (output != null) throw new IOException("USB çıkışı belirsiz."); output = ep; }
    }
    if (input == null || output == null) throw new IOException("USB veri uçları bulunamadı.");
    UsbDeviceConnection c = manager.openDevice(device);
    if (c == null) throw new IOException("USB bağlantısı açılamadı.");
    job.adopt(c);
    if (!c.claimInterface(pair[0], true) || !c.claimInterface(pair[1], true)) throw new IOException("USB arayüzü başka bir uygulamada açık.");
    byte[] line = {0, (byte) 0xc2, 1, 0, 0, 0, 8}; // 115200, 8N1.
    if (c.controlTransfer(0x21, 0x20, 0, pair[0].getId(), line, line.length, 500) != line.length
        || c.controlTransfer(0x21, 0x22, 1, pair[0].getId(), null, 0, 500) != 0)
      throw new IOException("USB seri portu hazırlanamadı.");
    final UsbEndpoint in = input, out = output;
    UsbRouteTransfer.Channel channel = new UsbRouteTransfer.Channel() {
      public long nowMs() { return SystemClock.elapsedRealtime(); }
      public boolean cancelled() { return job.cancelled; }
      public int read(byte[] bytes, int timeout) { return c.bulkTransfer(in, bytes, bytes.length, timeout); }
      public int write(byte[] bytes, int offset, int length, int timeout) { return c.bulkTransfer(out, bytes, offset, length, timeout); }
    };
    if(settings) UsbRouteTransfer.sendSettings(channel, route); else UsbRouteTransfer.send(channel, route);
  }
  private static final class Job {
    volatile boolean cancelled;
    private UsbDeviceConnection connection;
    synchronized void adopt(UsbDeviceConnection next) throws IOException {
      if (cancelled) { next.close(); throw new IOException("Aktarım iptal edildi."); }
      connection = next;
    }
    synchronized void close() { if (connection != null) { connection.close(); connection = null; } }
    synchronized void cancel() { cancelled = true; close(); }
  }
  /** The user's "iptal", and the screen going away. A permission that is being asked for is kept in {@link #pause}. */
  public void cancel() {
    pause();
    cancelPermission();
  }
  /** Behind another window, which may be Android's own permission question: only a transfer ends. */
  public void pause() {
    if (active != null) active.cancel();
  }
  private void cancelPermission() {
    pending = null;
    if (permission != null) { permission.cancel(); permission = null; }
  }
  public void close() {
    // Let a just-enqueued cancelled job enter its finally block and wipe its copy.
    closed = true; cancel(); worker.shutdown(); context.unregisterReceiver(receiver);
  }
}
