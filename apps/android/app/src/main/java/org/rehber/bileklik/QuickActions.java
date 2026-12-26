package org.rehber.bileklik;

import java.security.SecureRandom;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;

/**
 * Quick entry points from outside the main screen: launcher shortcuts ("Hızlı oku", "Asistana
 * sor", "Renk", "Para", "Acil yardım"), Quick Settings tiles and the assistant's offers.
 *
 * <p>{@link MainActivity} is exported (it is the launcher activity), so any app could start it
 * with an extra. A quick action therefore only runs with a single-use ticket issued in this process
 * by {@link QuickActionActivity} (which is not exported): another app cannot start the emergency
 * flow or the camera through MainActivity. Pure Java; the clock and random source are injected.
 */
final class QuickActions {
  static final String READ = "read", COLOR = "color", MONEY = "money", SOS = "sos",
      ASSISTANT = "assistant", BRIEFING = "briefing";
  /** What "Günün özeti" asks the assistant (the server's daily-briefing tool). */
  static final String BRIEFING_QUESTION = "günün özeti";
  /** Intent actions of {@link QuickActionActivity} (shortcuts.xml and the tiles use them). */
  static final String ACTION_PREFIX = "org.rehber.bileklik.action.QUICK_";
  static final String EXTRA_ACTION = "org.rehber.bileklik.extra.QUICK_ACTION",
      EXTRA_TICKET = "org.rehber.bileklik.extra.QUICK_TICKET";
  /** A ticket is good for one use within this many milliseconds. */
  static final long TICKET_TTL_MS = 60_000L;
  static final int MAX_TICKETS = 8;

  private static final Map<String, Pending> tickets = new LinkedHashMap<>();
  private static Random random = new SecureRandom();

  private static final class Pending {
    final String action;
    final long issuedAt;

    Pending(String action, long issuedAt) {
      this.action = action;
      this.issuedAt = issuedAt;
    }
  }

  /** The quick action named by an intent action ({@code …QUICK_READ} → {@code read}), or null. */
  static String fromIntentAction(String intentAction) {
    if (intentAction == null || !intentAction.startsWith(ACTION_PREFIX)) return null;
    String a = intentAction.substring(ACTION_PREFIX.length()).toLowerCase(java.util.Locale.ROOT);
    return isKnown(a) ? a : null;
  }

  static String intentAction(String action) {
    return ACTION_PREFIX + action.toUpperCase(java.util.Locale.ROOT);
  }

  static boolean isKnown(String action) {
    return READ.equals(action) || COLOR.equals(action) || MONEY.equals(action) || SOS.equals(action)
        || ASSISTANT.equals(action) || BRIEFING.equals(action);
  }

  /** A fresh single-use ticket for {@code action}. */
  static synchronized String issue(String action, long nowMs) {
    if (!isKnown(action)) throw new IllegalArgumentException("unknown quick action");
    expire(nowMs);
    while (tickets.size() >= MAX_TICKETS) {
      Iterator<String> it = tickets.keySet().iterator();
      it.next();
      it.remove();
    }
    byte[] b = new byte[16];
    random.nextBytes(b);
    StringBuilder t = new StringBuilder(32);
    for (byte x : b) t.append(String.format(java.util.Locale.ROOT, "%02x", x & 0xFF));
    tickets.put(t.toString(), new Pending(action, nowMs));
    return t.toString();
  }

  /** True once for a ticket issued for exactly this action and not yet expired. */
  static synchronized boolean redeem(String action, String ticket, long nowMs) {
    if (action == null || ticket == null) return false;
    expire(nowMs);
    Pending p = tickets.get(ticket);
    if (p == null || !p.action.equals(action)) return false;
    tickets.remove(ticket);
    return true;
  }

  private static void expire(long nowMs) {
    Iterator<Pending> it = tickets.values().iterator();
    while (it.hasNext()) {
      Pending p = it.next();
      if (nowMs - p.issuedAt > TICKET_TTL_MS || nowMs < p.issuedAt) it.remove();
    }
  }

  /** Tests only. */
  static synchronized void resetForTest(Random r) {
    tickets.clear();
    random = r;
  }

  /** What the screen announces when it opens from a shortcut or tile (TalkBack off). */
  static String announcement(String action) {
    switch (action == null ? "" : action) {
      case READ:
        return "Hızlı oku. Yazıyı kameraya tut.";
      case COLOR:
        return "Renk tanı. Kamerayı nesneye yaklaştır.";
      case MONEY:
        return "Para tanı. Banknotu düz tut.";
      case SOS:
        return "Acil yardım.";
      case ASSISTANT:
        return "Asistana sor.";
      case BRIEFING:
        return "Günün özeti soruluyor.";
      default:
        return "";
    }
  }

  private QuickActions() {}
}
