package org.rehber.bileklik;

/**
 * The gestures of the app's own voice (SelfVoice), used when no screen reader runs. They are
 * TalkBack's: a resting or slowly moving finger reads what is under it, a quick swipe right or left
 * goes to the next or previous item, down or up to the next or previous heading, a double tap
 * anywhere activates the item last read, two fingers scroll, a two-finger tap silences. Holding two
 * fingers still for a second and a half turns the voice on and off. Someone who later moves on to
 * TalkBack has nothing to unlearn. Pure Java: the caller passes positions in dp and a clock.
 */
final class TouchReader {
  enum Kind { EXPLORE, NEXT, PREVIOUS, NEXT_HEADING, PREVIOUS_HEADING, ACTIVATE, SCROLL, HUSH, TOGGLE }

  static final class Act {
    final Kind kind;
    final float x, y;

    Act(Kind kind, float x, float y) {
      this.kind = kind;
      this.x = x;
      this.y = y;
    }
  }

  static final long REST_MS = 120, SWIPE_MS = 300, DOUBLE_TAP_MS = 320, HOLD_MS = 1500, TWO_TAP_MS = 300;

  private final float swipe, slop;
  private boolean fingerDown, two, exploring, moved, held;
  private float x0, y0, x, y, lastTwoY;
  private long t0, twoSince, lastTapUp = Long.MIN_VALUE / 2;
  private boolean tapWaits, secondTap;

  /** @param swipe shortest swipe, @param slop movement that still counts as resting (both in dp) */
  TouchReader(float swipe, float slop) {
    this.swipe = swipe;
    this.slop = slop;
  }

  Act down(float px, float py, long now) {
    secondTap = tapWaits && now - lastTapUp <= DOUBLE_TAP_MS;
    Act late = tapWaits && !secondTap ? new Act(Kind.EXPLORE, x, y) : null;
    tapWaits = false;
    fingerDown = true;
    two = exploring = moved = held = false;
    x0 = x = px;
    y0 = y = py;
    t0 = now;
    return late;
  }

  /** A second finger joined. */
  Act pointerDown(float px, float py, long now) {
    two = true;
    twoSince = now;
    lastTwoY = Float.NaN;
    x0 = (x0 + px) / 2;
    y0 = (y0 + py) / 2;
    return null;
  }

  Act move(float px, float py, long now) {
    if (!fingerDown || two) return null;
    x = px;
    y = py;
    if (exploring) return new Act(Kind.EXPLORE, x, y);
    if (Math.hypot(x - x0, y - y0) > slop) moved = true;
    // Still fast enough for a swipe: decided when the finger lifts or the time is up.
    if (now - t0 <= SWIPE_MS && moved) return null;
    return tick(now);
  }

  /** Two fingers moved; {@code px, py} is the point between them. */
  Act moveTwo(float px, float py, long now) {
    if (!two) return null;
    float from = Float.isNaN(lastTwoY) ? y0 : lastTwoY;
    if (!moved && Math.hypot(px - x0, py - y0) <= slop) return null;
    moved = true;
    lastTwoY = py;
    return new Act(Kind.SCROLL, 0, from - py);
  }

  Act up(float px, float py, long now) {
    if (!fingerDown) return null;
    fingerDown = false;
    if (two) return !moved && !held && now - twoSince <= TWO_TAP_MS ? new Act(Kind.HUSH, px, py) : null;
    if (exploring) return null;
    float dx = px - x0, dy = py - y0;
    if (now - t0 <= SWIPE_MS && Math.max(Math.abs(dx), Math.abs(dy)) >= swipe) {
      if (Math.abs(dx) >= Math.abs(dy)) return new Act(dx > 0 ? Kind.NEXT : Kind.PREVIOUS, px, py);
      return new Act(dy > 0 ? Kind.NEXT_HEADING : Kind.PREVIOUS_HEADING, px, py);
    }
    x = px;
    y = py;
    if (secondTap && !moved) return new Act(Kind.ACTIVATE, px, py);
    tapWaits = true;
    lastTapUp = now;
    return null;
  }

  /** The gesture was taken away (another window, a third finger): nothing happens. */
  void cancel() {
    fingerDown = tapWaits = two = exploring = false;
  }

  /** Time passed without a touch event; call it every ~50 ms while {@link #waiting()}. */
  Act tick(long now) {
    if (fingerDown && two) {
      if (held || moved || now - twoSince < HOLD_MS) return null;
      held = true;
      return new Act(Kind.TOGGLE, x, y);
    }
    if (fingerDown) {
      if (exploring || now - t0 < (moved ? SWIPE_MS : REST_MS) || secondTap && now - t0 < SWIPE_MS) return null;
      exploring = true;
      return new Act(Kind.EXPLORE, x, y);
    }
    if (tapWaits && now - lastTapUp > DOUBLE_TAP_MS) {
      tapWaits = false;
      return new Act(Kind.EXPLORE, x, y);
    }
    return null;
  }

  boolean waiting() {
    return fingerDown || tapWaits;
  }

  /** Name, state, kind: "Sessiz mod, kapalı, anahtar". */
  static String speech(
      String name, String className, boolean heading, boolean clickable, boolean enabled,
      boolean checkable, boolean checked, boolean selected) {
    StringBuilder b = new StringBuilder(name);
    String cls = className == null ? "" : className.substring(className.lastIndexOf('.') + 1);
    boolean sw = cls.equals("Switch") || cls.equals("ToggleButton");
    if (checkable) b.append(sw ? (checked ? ", açık" : ", kapalı") : (checked ? ", seçili" : ", seçili değil"));
    else if (selected) b.append(", seçili");
    if (sw) b.append(", anahtar");
    else if (cls.equals("Spinner")) b.append(", liste");
    else if (cls.equals("EditText")) b.append(", yazı alanı");
    else if (heading) b.append(", başlık");
    else if (!checkable && clickable) b.append(", düğme");
    if (!enabled) b.append(", şu an kapalı");
    return b.toString();
  }
}
