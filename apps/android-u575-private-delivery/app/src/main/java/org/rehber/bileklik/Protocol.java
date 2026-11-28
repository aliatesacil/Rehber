package org.rehber.bileklik;

import java.util.UUID;

public final class Protocol {
  public static final UUID SERVICE = UUID.fromString("b87a0000-1e75-4bd0-a6f5-2d7b739a1000"),
      CMD = UUID.fromString("b87a0001-1e75-4bd0-a6f5-2d7b739a1000"),
      EVENT = UUID.fromString("b87a0002-1e75-4bd0-a6f5-2d7b739a1000"),
      CCC = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb");
  public static final int HEARTBEAT = 0,
      LEFT = 1,
      RIGHT = 2,
      STRAIGHT = 3,
      ARRIVED = 4,
      STOP = 5,
      FIND = 6,
      STOP_ALL = 7;

  public static byte crc(byte[] a, int n) {
    byte c = (byte) 0xA5;
    for (int i = 0; i < n; i++) c ^= a[i];
    return c;
  }

  public static byte[] command(int op, int seq) {
    byte[] p = {1, (byte) op, (byte) seq, 0};
    p[3] = crc(p, 3);
    return p;
  }

  public static boolean validEvent(byte[] p) {
    return p != null && p.length == 8 && p[0] == 1 && p[7] == crc(p, 7);
  }

  private Protocol() {}
}
