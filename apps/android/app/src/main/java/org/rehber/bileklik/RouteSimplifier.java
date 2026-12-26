package org.rehber.bileklik;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Fits a phone route (up to 500 recorded points, or a dense GPS track) into what the wristband's
 * RBR2 decoder accepts ({@link RouteBinary#encode}): at most 100 points, 25–200 m apart, start
 * "straight", end "arrived", and every middle cue equal to the turn the geometry makes (over 25°
 * right = RIGHT, over 25° left = LEFT, else STRAIGHT; no turn sharper than 135°).
 *
 * <p>Steps, all in a local metric plane: Douglas–Peucker with a small tolerance (tried from
 * {@link #TOLERANCES_M}), then points closer than {@link #MIN_GAP_M} are merged (removing the one
 * that moves the line least), GPS spikes and zig-zags that would be a U-turn or a false turn cue
 * are dropped when that moves the line less than {@link #MAX_DEVIATION_M}, and segments longer than {@link #MAX_GAP_M} get evenly
 * spaced points on the same straight line (shape unchanged). Cues are then recomputed with the
 * decoder's own integer arithmetic, and the result is only returned after {@code encode()}
 * accepted it and the measured deviation from the original line stayed within
 * {@link #MAX_DEVIATION_M} (the wristband pauses beyond 14 m off the line, see {@link Navigation}).
 *
 * <p>Text notes do not survive: RBR2 carries no text. The phone keeps the full route for its own
 * navigation.
 */
public final class RouteSimplifier {
  public static final int MAX_POINTS = 100;
  /** Safety margins inside RouteBinary's 25–200 m. */
  static final double MIN_GAP_M = 30.0, MAX_GAP_M = 190.0;
  static final double MAX_PLANNED_TURN_DEG = 132.0;
  /**
   * Douglas–Peucker tolerances, smallest first: the first one that fits is used. Not below 5 m:
   * recorded points carry GPS error of a few metres, and a kept wiggle of more than 25° would
   * make the wristband vibrate a turn on a straight street.
   */
  static final double[] TOLERANCES_M = {5, 6, 8, 10};
  /** Largest allowed distance between the original line and the wristband line. */
  public static final double MAX_DEVIATION_M = 12.0;
  private static final double M_PER_DEG = 111194.926644559;
  private static final double SAMPLE_STEP_M = 5.0;

  public static final class Result {
    public final List<Navigation.Point> points;
    /** Douglas–Peucker tolerance used; 0 when the route already fitted unchanged. */
    public final double toleranceM;
    /** Measured largest distance between the original and the simplified line (both ways). */
    public final double maxDeviationM;
    public final boolean changed;

    Result(List<Navigation.Point> points, double toleranceM, double maxDeviationM, boolean changed) {
      this.points = Collections.unmodifiableList(new ArrayList<>(points));
      this.toleranceM = toleranceM;
      this.maxDeviationM = maxDeviationM;
      this.changed = changed;
    }

    /** "Rota bileklik için 42 noktaya sadeleştirildi; yoldan en fazla 6 metre sapar." */
    public String speech() {
      if (!changed) return "";
      return "Rota bileklik için " + points.size() + " noktaya sadeleştirildi; yoldan en fazla "
          + Math.max(1, Math.round(Math.ceil(maxDeviationM))) + " metre sapar. Noktalardaki"
          + " sesli notlar bileklikte çalınmaz.";
    }
  }

  /** A planned vertex: plane coordinates plus the exact latitude/longitude it came from. */
  private static final class V {
    final double x, y, lat, lon;
    final int source; // index in the original route, or -1 for a point added on a straight line

    V(double x, double y, double lat, double lon, int source) {
      this.x = x;
      this.y = y;
      this.lat = lat;
      this.lon = lon;
      this.source = source;
    }
  }

  /** Throws IllegalArgumentException with a speakable Turkish reason when no fit exists. */
  public static Result forWristband(List<Navigation.Point> route) {
    if (route == null || route.size() < 2)
      throw new IllegalArgumentException("Rota en az iki nokta içermeli.");
    for (Navigation.Point p : route)
      if (p == null || !Double.isFinite(p.lat) || !Double.isFinite(p.lon))
        throw new IllegalArgumentException("Rotada geçersiz nokta var.");
    if (route.size() <= MAX_POINTS) {
      try {
        RouteBinary.encode(route);
        return new Result(route, 0, 0, false);
      } catch (IllegalArgumentException needsWork) {
        // fall through to simplification
      }
    }
    double lat0 = route.get(0).lat, lon0 = route.get(0).lon;
    double kx = M_PER_DEG * Math.cos(Math.toRadians(lat0)), ky = M_PER_DEG;
    V[] orig = new V[route.size()];
    for (int i = 0; i < orig.length; i++) {
      Navigation.Point p = route.get(i);
      orig[i] = new V((p.lon - lon0) * kx, (p.lat - lat0) * ky, p.lat, p.lon, i);
    }
    double length = 0;
    for (int i = 1; i < orig.length; i++) length += dist(orig[i - 1], orig[i]);
    double limit = (MAX_POINTS - 1) * MAX_GAP_M;
    if (length > limit)
      throw new IllegalArgumentException(
          String.format(
              Locale.forLanguageTag("tr-TR"),
              "Rota bileklik için çok uzun: yaklaşık %.1f kilometre, en fazla %.1f kilometre"
                  + " taşınır. Rotayı iki parçaya böl.",
              length / 1000.0,
              limit / 1000.0));
    String lastError = "Rota bileklik biçimine sığdırılamadı.";
    for (double eps : TOLERANCES_M) {
      try {
        List<V> plan = plan(orig, eps);
        if (plan.size() > MAX_POINTS) {
          lastError =
              "Rota bileklik için çok kıvrımlı: " + MAX_POINTS + " noktaya sığmıyor. Rotayı iki"
                  + " parçaya böl.";
          continue;
        }
        List<Navigation.Point> out = withCues(plan);
        RouteBinary.encode(out);
        new Navigation(out);
        double dev = deviation(orig, plan);
        if (dev > MAX_DEVIATION_M) {
          lastError =
              "Rota sadeleştirilince yoldan " + Math.round(dev) + " metre sapıyor; bileklik için"
                  + " güvenli değil. Rotayı iki parçaya böl.";
          continue;
        }
        return new Result(out, eps, dev, true);
      } catch (IllegalArgumentException e) {
        lastError = e.getMessage();
      }
    }
    throw new IllegalArgumentException(lastError);
  }

  // ---- planning -------------------------------------------------------------------------------

  private static List<V> plan(V[] orig, double eps) {
    List<V> kept = new ArrayList<>();
    boolean[] keep = douglasPeucker(orig, eps);
    for (int i = 0; i < orig.length; i++) if (keep[i]) kept.add(orig[i]);
    boolean changed = true;
    while (changed) {
      changed = mergeShortest(kept, orig) || dropSpike(kept, orig) || dropWiggle(kept, orig);
    }
    return splitLong(kept);
  }

  static boolean[] douglasPeucker(V[] p, double eps) {
    boolean[] keep = new boolean[p.length];
    keep[0] = keep[p.length - 1] = true;
    ArrayDeque<int[]> stack = new ArrayDeque<>();
    stack.push(new int[] {0, p.length - 1});
    while (!stack.isEmpty()) {
      int[] r = stack.pop();
      int a = r[0], b = r[1], best = -1;
      double max = -1;
      for (int k = a + 1; k < b; k++) {
        double d = segmentDistance(p[k].x, p[k].y, p[a], p[b]);
        if (d > max) {
          max = d;
          best = k;
        }
      }
      if (best >= 0 && max > eps) {
        keep[best] = true;
        stack.push(new int[] {a, best});
        stack.push(new int[] {best, b});
      }
    }
    return keep;
  }

  /** Removes one point of the shortest too-short segment; false when none is too short. */
  private static boolean mergeShortest(List<V> kept, V[] orig) {
    int shortest = -1;
    double min = MIN_GAP_M;
    for (int k = 0; k + 1 < kept.size(); k++) {
      double d = dist(kept.get(k), kept.get(k + 1));
      if (d < min) {
        min = d;
        shortest = k;
      }
    }
    if (shortest < 0) return false;
    if (kept.size() <= 2)
      throw new IllegalArgumentException(
          "Başlangıç ile varış arası 30 metreden kısa; bileklik rotası olamaz.");
    int a = shortest, b = shortest + 1; // candidates for removal
    double costA = a >= 1 ? removalCost(kept, a, orig) : Double.MAX_VALUE;
    double costB = b <= kept.size() - 2 ? removalCost(kept, b, orig) : Double.MAX_VALUE;
    kept.remove(costA <= costB ? a : b);
    return true;
  }

  /** Drops one vertex whose turn is sharper than the decoder allows, if it is only a GPS spike. */
  private static boolean dropSpike(List<V> kept, V[] orig) {
    for (int k = 1; k + 1 < kept.size(); k++) {
      if (Math.abs(turnDeg(kept.get(k - 1), kept.get(k), kept.get(k + 1))) <= MAX_PLANNED_TURN_DEG)
        continue;
      if (removalCost(kept, k, orig) <= MAX_DEVIATION_M) {
        kept.remove(k);
        return true;
      }
      int near = kept.get(k).source >= 0 ? kept.get(k).source + 1 : k + 1;
      throw new IllegalArgumentException(
          "Rotada keskin geri dönüş var (" + near + ". nokta yakınında). Bileklik U dönüşünü"
              + " taşıyamaz; rotayı o noktada iki parçaya böl.");
    }
    return false;
  }

  /**
   * Drops one vertex of a GPS zig-zag: a vertex that would be a turn cue (over 25°) while it and
   * an opposite turn right next to it (or both neighbours) add up to under 25°, so the path keeps
   * its direction. Without this the wristband would vibrate "turn" on a straight street. Of the
   * zig-zag's vertices the one whose removal moves the line least goes, and only when that is at
   * most {@link #MAX_DEVIATION_M}; a real corner changes the direction and is never touched.
   */
  private static boolean dropWiggle(List<V> kept, V[] orig) {
    int n = kept.size();
    if (n < 4) return false;
    double[] t = new double[n];
    for (int k = 1; k + 1 < n; k++) t[k] = turnDeg(kept.get(k - 1), kept.get(k), kept.get(k + 1));
    for (int k = 1; k + 1 < n; k++) {
      if (Math.abs(t[k]) <= 25) continue;
      boolean prev = k >= 2, next = k + 2 < n;
      List<Integer> group = new ArrayList<>(3);
      if (prev && next && Math.abs(t[k - 1] + t[k] + t[k + 1]) < 25) {
        group.add(k - 1);
        group.add(k + 1);
      }
      if (prev && Math.abs(t[k - 1] + t[k]) < 25) group.add(k - 1);
      if (next && Math.abs(t[k] + t[k + 1]) < 25) group.add(k + 1);
      if (group.isEmpty()) continue;
      group.add(k);
      int best = -1;
      double bestCost = MAX_DEVIATION_M;
      for (int g : group) {
        double cost = removalCost(kept, g, orig);
        if (cost <= bestCost) {
          bestCost = cost;
          best = g;
        }
      }
      if (best >= 0) {
        kept.remove(best);
        return true;
      }
    }
    return false;
  }

  /** How far the original line strays from the chord that replaces kept[k]. */
  private static double removalCost(List<V> kept, int k, V[] orig) {
    V a = kept.get(k - 1), b = kept.get(k + 1);
    int from = a.source >= 0 ? a.source : 0;
    int to = b.source >= 0 ? b.source : orig.length - 1;
    double max = segmentDistance(kept.get(k).x, kept.get(k).y, a, b);
    for (int i = from; i <= to; i++) max = Math.max(max, segmentDistance(orig[i].x, orig[i].y, a, b));
    return max;
  }

  /** Adds evenly spaced points on segments longer than {@link #MAX_GAP_M}; the shape is unchanged. */
  private static List<V> splitLong(List<V> kept) {
    List<V> out = new ArrayList<>(kept.size() * 2);
    out.add(kept.get(0));
    for (int k = 1; k < kept.size(); k++) {
      V a = kept.get(k - 1), b = kept.get(k);
      int parts = (int) Math.ceil(dist(a, b) / MAX_GAP_M);
      for (int j = 1; j < parts; j++) {
        double t = (double) j / parts;
        out.add(
            new V(
                a.x + (b.x - a.x) * t,
                a.y + (b.y - a.y) * t,
                a.lat + (b.lat - a.lat) * t,
                a.lon + (b.lon - a.lon) * t,
                -1));
      }
      out.add(b);
    }
    return out;
  }

  /** Points with cues computed exactly as RouteBinary checks them (rounded 1e-7 degrees). */
  private static List<Navigation.Point> withCues(List<V> plan) {
    int n = plan.size();
    int[] lat = new int[n], lon = new int[n];
    for (int i = 0; i < n; i++) {
      lat[i] = (int) Math.rint(plan.get(i).lat * 1e7);
      lon[i] = (int) Math.rint(plan.get(i).lon * 1e7);
    }
    List<Navigation.Point> out = new ArrayList<>(n);
    for (int i = 0; i < n; i++) {
      int cue;
      if (i == 0) cue = Protocol.STRAIGHT;
      else if (i == n - 1) cue = Protocol.ARRIVED;
      else {
        double delta = bearing(lat, lon, i, i + 1) - bearing(lat, lon, i - 1, i);
        while (delta > 180) delta -= 360;
        while (delta < -180) delta += 360;
        if (Math.abs(delta) > 135)
          throw new IllegalArgumentException(
              "Rotada keskin geri dönüş var. Bileklik U dönüşünü taşıyamaz; rotayı iki parçaya böl.");
        cue = delta > 25 ? Protocol.RIGHT : delta < -25 ? Protocol.LEFT : Protocol.STRAIGHT;
      }
      out.add(
          new Navigation.Point(
              plan.get(i).lat, plan.get(i).lon, RouteRecorder.defaultInstruction(cue), cue));
    }
    return out;
  }

  /** Same formula as RouteBinary.bearing (degrees, clockwise from north). */
  private static double bearing(int[] lat, int[] lon, int a, int b) {
    double dx = ((double) lon[b] - lon[a]) * Math.cos((lat[a] + (double) lat[b]) * .5e-7 * Math.PI / 180);
    return Math.atan2(dx, (double) lat[b] - lat[a]) * 180 / Math.PI;
  }

  // ---- geometry -------------------------------------------------------------------------------

  private static double dist(V a, V b) {
    return Math.hypot(b.x - a.x, b.y - a.y);
  }

  /** Signed turn at b in degrees: positive = right (clockwise), as in RouteBinary. */
  static double turnDeg(V a, V b, V c) {
    double h1 = Math.atan2(b.x - a.x, b.y - a.y), h2 = Math.atan2(c.x - b.x, c.y - b.y);
    double d = Math.toDegrees(h2 - h1);
    while (d > 180) d -= 360;
    while (d < -180) d += 360;
    return d;
  }

  private static double segmentDistance(double px, double py, V a, V b) {
    double dx = b.x - a.x, dy = b.y - a.y, len2 = dx * dx + dy * dy;
    double t = len2 == 0 ? 0 : Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / len2));
    return Math.hypot(px - (a.x + t * dx), py - (a.y + t * dy));
  }

  private static double polylineDistance(double px, double py, List<V> line) {
    double best = Double.MAX_VALUE;
    for (int k = 1; k < line.size(); k++)
      best = Math.min(best, segmentDistance(px, py, line.get(k - 1), line.get(k)));
    return best;
  }

  /** Largest distance from either line to the other, sampled every {@link #SAMPLE_STEP_M}. */
  static double deviation(V[] orig, List<V> simple) {
    List<V> original = new ArrayList<>(orig.length);
    Collections.addAll(original, orig);
    return Math.max(oneWay(original, simple), oneWay(simple, original));
  }

  private static double oneWay(List<V> from, List<V> to) {
    double max = 0;
    for (int k = 1; k < from.size(); k++) {
      V a = from.get(k - 1), b = from.get(k);
      int steps = Math.max(1, (int) Math.ceil(dist(a, b) / SAMPLE_STEP_M));
      for (int j = 0; j <= steps; j++) {
        double t = (double) j / steps;
        max = Math.max(max, polylineDistance(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, to));
      }
    }
    return max;
  }

  /** Measured deviation between two routes in metres (for tests and the spoken summary). */
  public static double deviationM(List<Navigation.Point> original, List<Navigation.Point> simple) {
    double lat0 = original.get(0).lat, lon0 = original.get(0).lon;
    double kx = M_PER_DEG * Math.cos(Math.toRadians(lat0));
    V[] o = new V[original.size()];
    for (int i = 0; i < o.length; i++) {
      Navigation.Point p = original.get(i);
      o[i] = new V((p.lon - lon0) * kx, (p.lat - lat0) * M_PER_DEG, p.lat, p.lon, i);
    }
    List<V> s = new ArrayList<>(simple.size());
    for (Navigation.Point p : simple)
      s.add(new V((p.lon - lon0) * kx, (p.lat - lat0) * M_PER_DEG, p.lat, p.lon, -1));
    return deviation(o, s);
  }

  private RouteSimplifier() {}
}
