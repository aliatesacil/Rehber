package org.rehber.bileklik;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.List;
import java.util.zip.CRC32;

/** RBR2: integer coordinates and checks identical to the wristband's route decoder. */
public final class RouteBinary {
  public static byte[] encode(List<Navigation.Point> points) {
    if (points == null || points.size() < 2 || points.size() > 100)
      throw new IllegalArgumentException("Bilekliğe kaydedilecek rota 2–100 nokta içermeli.");
    int n = points.size();
    int[] lat = new int[n], lon = new int[n];
    for (int i = 0; i < n; i++) {
      Navigation.Point p = points.get(i);
      if (p == null || !Double.isFinite(p.lat) || !Double.isFinite(p.lon)
          || Math.abs(p.lat) > 85 || Math.abs(p.lon) > 180
          || p.cue < 1 || p.cue > 4 || (i == n - 1) != (p.cue == 4)
          || (i == 0 && p.cue != 3))
        throw new IllegalArgumentException("İlk rota noktası düz, son nokta varış olmalı.");
      lat[i] = (int) Math.rint(p.lat * 1e7);
      lon[i] = (int) Math.rint(p.lon * 1e7);
      if (i > 0) {
        double y = (double) lat[i] - lat[i - 1];
        double x = ((double) lon[i] - lon[i - 1]) * Math.cos((lat[i] + (double) lat[i - 1]) * .5e-7 * Math.PI / 180);
        double distance = Math.hypot(x, y) * .0111194926644559;
        if (distance < 25 || distance > 200)
          throw new IllegalArgumentException("Bileklik rotasının noktaları 25–200 metre aralıklı olmalı.");
      }
    }
    for (int i = 1; i + 1 < n; i++) {
      double delta = bearing(lat, lon, i, i + 1) - bearing(lat, lon, i - 1, i);
      while (delta > 180) delta -= 360;
      while (delta < -180) delta += 360;
      int expected = delta > 25 ? 2 : delta < -25 ? 1 : 3;
      if (Math.abs(delta) > 135 || points.get(i).cue != expected)
        throw new IllegalArgumentException("Rota dönüş işaretleri yolun yönüyle uyuşmuyor veya U dönüşü içeriyor.");
    }
    ByteBuffer out = ByteBuffer.allocate(12 + 9 * n).order(ByteOrder.LITTLE_ENDIAN);
    out.put(new byte[] {'R', 'B', 'R', '2'}).putShort((short) n).putShort((short) 0);
    for (int i = 0; i < n; i++) out.putInt(lat[i]).putInt(lon[i]).put((byte) points.get(i).cue);
    CRC32 crc = new CRC32(); crc.update(out.array(), 0, out.position());
    out.putInt((int) crc.getValue());
    return out.array();
  }
  private static double bearing(int[] lat, int[] lon, int a, int b) {
    double dx = ((double) lon[b] - lon[a]) * Math.cos((lat[a] + (double) lat[b]) * .5e-7 * Math.PI / 180);
    return Math.atan2(dx, (double) lat[b] - lat[a]) * 180 / Math.PI;
  }
  public static long checksum(byte[] data) {
    if (data == null || data.length < 30 || data.length > 912) throw new IllegalArgumentException("Rota boyutu geçersiz.");
    return Integer.toUnsignedLong(ByteBuffer.wrap(data, data.length - 4, 4).order(ByteOrder.LITTLE_ENDIAN).getInt());
  }
  private RouteBinary() {}
}
