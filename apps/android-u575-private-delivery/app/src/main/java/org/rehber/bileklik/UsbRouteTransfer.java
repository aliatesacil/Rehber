package org.rehber.bileklik;

import java.io.IOException;
import java.util.Locale;
import java.util.Arrays;

/** Bounded stop-and-wait service protocol, independent of Android USB callbacks. */
public final class UsbRouteTransfer {
  public interface Channel {
    long nowMs();
    boolean cancelled();
    int read(byte[] data, int timeoutMs) throws IOException;
    int write(byte[] data, int offset, int length, int timeoutMs) throws IOException;
  }
  public static void send(Channel io, byte[] route) throws IOException {
    long crc = RouteBinary.checksum(route);
    sendFramed(io, route, crc, 'H', "REHBER-V10-ROUTE/1 MAX=912", 'F', "READY-V10-FLASH1", "OK-V10-FLASH1", 6000);
  }
  public static void sendSettings(Channel io, byte[] settings) throws IOException {
    sendFramed(io, settings, CellularSettingsBinary.checksum(settings), 'K', "REHBER-V10-CONFIG/1 MAX=4366", 'P', "READY-V10-CONFIG1", "OK-V10-CONFIG1", 10000);
  }
  private static void sendFramed(Channel io, byte[] route, long crc, char identityCommand, String identity,
      char uploadCommand, String ready, String receiptPrefix, int transferMs) throws IOException {
    byte[] frame = new byte[route.length + 2];
    frame[0] = (byte) route.length; frame[1] = (byte) (route.length >> 8);
    System.arraycopy(route, 0, frame, 2, route.length);
    try {
    // Drain bounded stale diagnostics before the read-only identity handshake.
    byte[] scratch = new byte[128]; long until = io.nowMs() + 350; int drained = 0;
    while (io.nowMs() < until) {
      check(io); int n = io.read(scratch, 25);
      if (n > 0 && (drained += n) > 4096) throw new IOException("USB yanıtı beklenenden uzun.");
    }
    write(io, new byte[] {(byte)identityCommand}, io.nowMs() + 1000);
    line(io, identity, receiptPrefix, io.nowMs() + 3000);
    write(io, new byte[] {(byte)uploadCommand}, io.nowMs() + 1000);
    line(io, ready, receiptPrefix, io.nowMs() + 3000);
    long deadline = io.nowMs() + transferMs;
    write(io, frame, deadline);
    line(io, String.format(Locale.ROOT, "%s %08X", receiptPrefix, crc), receiptPrefix, deadline);
    } finally { Arrays.fill(frame, (byte)0); }
  }
  private static void check(Channel io) throws IOException {
    if (io.cancelled()) throw new IOException("Aktarım iptal edildi. READ düğmesini bırak.");
  }
  private static void write(Channel io, byte[] bytes, long deadline) throws IOException {
    for (int at = 0; at < bytes.length; ) {
      check(io);
      if (io.nowMs() >= deadline) throw new IOException("USB yazma süresi doldu.");
      int length = Math.min(64, bytes.length - at);
      int count = io.write(bytes, at, length, 200);
      if (count <= 0 || count > length) throw new IOException("USB bağlantısına yazılamadı.");
      at += count;
    }
  }
  private static void line(Channel io, String expected, String receiptPrefix, long deadline) throws IOException {
    byte[] buffer = new byte[128]; StringBuilder line = new StringBuilder(); int total = 0;
    while (io.nowMs() < deadline) {
      check(io); int count = io.read(buffer, 100);
      if (count > buffer.length) throw new IOException("Geçersiz USB yanıtı.");
      for (int i = 0; i < count; i++) {
        if (++total > 4096) throw new IOException("USB yanıt sınırı aşıldı.");
        int b = buffer[i] & 255;
        if (b == '\r') continue;
        if (b == '\n') {
          String response = line.toString(); line.setLength(0);
          if (response.equals(expected)) return;
          if (response.startsWith("ERR")) throw new IOException("Bileklik aktarımı reddetti. READ basılı, STOP serbest ve diğer işlemler kapalı olmalı.");
          if (response.startsWith(receiptPrefix)) throw new IOException("Kayıt onayı gönderilen veriyle eşleşmedi.");
        } else {
          if (b < 32 || b > 126 || line.length() >= 160) throw new IOException("Bileklik USB yanıtı geçersiz.");
          line.append((char) b);
        }
      }
    }
    throw new IOException("Bileklikten beklenen onay alınamadı. READ düğmesini bırak.");
  }
  private UsbRouteTransfer() {}
}
