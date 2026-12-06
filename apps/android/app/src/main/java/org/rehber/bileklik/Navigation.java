package org.rehber.bileklik;

import java.util.*;

/** Ordered, human-reviewed waypoints. No path planning or road-safety inference. */
public final class Navigation {
  public static final class Point {
    public final double lat, lon;
    public final String instruction;
    public final int cue;

    public Point(double lat, double lon, String instruction, int cue) {
      if (!Double.isFinite(lat)
          || !Double.isFinite(lon)
          || Math.abs(lat) > 85
          || Math.abs(lon) > 180
          || instruction == null
          || instruction.trim().isEmpty()
          || instruction.length() > 250
          || cue < 1
          || cue > 4) throw new IllegalArgumentException("Geçersiz rota noktası");
      this.lat = lat;
      this.lon = lon;
      this.instruction = instruction;
      this.cue = cue;
    }
  }

  public static final class Result {
    public final int cue;
    public final String speech;
    public final boolean hold, finished;

    Result(int c, String s, boolean h, boolean f) {
      cue = c;
      speech = s;
      hold = h;
      finished = f;
    }
  }

  private final List<Point> points;
  private int index = 0, hits = 0, preWarnedIndex = -1;
  private boolean softOffRouteWarned = false;
  private long lastFix = -1;

  public Navigation(List<Point> ps) {
    if (ps == null || ps.size() < 2 || ps.size() > 500)
      throw new IllegalArgumentException("Rota 2–500 nokta içermeli");
    for (int i = 1; i < ps.size(); i++) {
      double d = distance(ps.get(i - 1).lat, ps.get(i - 1).lon, ps.get(i).lat, ps.get(i).lon);
      if (d < 25 || d > 200)
        throw new IllegalArgumentException("Noktalar 25–200 metre aralıklı olmalı");
    }
    if (ps.get(ps.size() - 1).cue != Protocol.ARRIVED)
      throw new IllegalArgumentException("Son nokta varış olmalı");
    for (int i = 0; i < ps.size() - 1; i++)
      if (ps.get(i).cue == Protocol.ARRIVED)
        throw new IllegalArgumentException("Erken varış noktası");
    points = Collections.unmodifiableList(new ArrayList<>(ps));
  }

  public Result update(
      double lat, double lon, float accuracy, long ageMs, long fixMs, float speed) {
    if (index >= points.size()) return new Result(-1, "Rota tamamlandı", false, true);
    if (!Double.isFinite(lat)
        || !Double.isFinite(lon)
        || Math.abs(lat) > 85
        || Math.abs(lon) > 180
        || !Float.isFinite(accuracy)
        || accuracy <= 0
        || ageMs < 0
        || ageMs > 10000
        || !Float.isFinite(speed)
        || speed < 0
        || speed > 3.5f) return hold("Konum güvenilir değil. Yönlendirme duraklatıldı.");
    if (accuracy > 12)
      return hold("GPS sinyali zayıfladı (binalar arası olabilir). Yönlendirme duraklatıldı.");
    if (fixMs <= lastFix) return new Result(-1, "", false, false);
    lastFix = fixMs;
    Point target = points.get(index);
    double remaining = distance(lat, lon, target.lat, target.lon);
    if (index == 0 && remaining > 20)
      return hold("Rotanın başlangıcına git. Başlangıç noktasından uzaktasın.");
    if (index > 0) {
      double ct = crossTrack(lat, lon, points.get(index - 1), target);
      if (ct > 25) {
        softOffRouteWarned = true;
        return hold("Rotadan uzaklaştın. Durup konumunu kontrol et.");
      }
      if (ct > 14 && !softOffRouteWarned) {
        softOffRouteWarned = true;
        return new Result(
            -1, "Rotadan hafifçe uzaklaşıyorsun, yönünü kontrol et.", false, false);
      }
      if (ct <= 11) softOffRouteWarned = false;
    }
    if (remaining <= 12) {
      hits++;
      if (hits >= 2) {
        index++;
        hits = 0;
        softOffRouteWarned = false;
        return new Result(target.cue, target.instruction, false, index == points.size());
      }
    } else {
      hits = 0;
      if (remaining > 15
          && remaining <= 30
          && preWarnedIndex != index
          && (target.cue == Protocol.LEFT
              || target.cue == Protocol.RIGHT
              || target.cue == Protocol.ARRIVED)) {
        preWarnedIndex = index;
        long approx = Math.max(15, Math.round(remaining / 5.0) * 5);
        return new Result(
            -1, "Yaklaşık " + approx + " metre sonra: " + target.instruction, false, false);
      }
    }
    return new Result(-1, "", false, false);
  }

  private Result hold(String text) {
    hits = 0;
    return new Result(Protocol.STOP, text, true, false);
  }

  public int index() {
    return index;
  }

  public static double distance(double a, double b, double c, double d) {
    double la = Math.toRadians(c - a), lo = Math.toRadians(d - b);
    double v =
        Math.sin(la / 2) * Math.sin(la / 2)
            + Math.cos(Math.toRadians(a))
                * Math.cos(Math.toRadians(c))
                * Math.sin(lo / 2)
                * Math.sin(lo / 2);
    return 6371000 * 2 * Math.atan2(Math.sqrt(v), Math.sqrt(Math.max(0, 1 - v)));
  }

  static double crossTrack(double lat, double lon, Point a, Point b) {
    double scale = 111194.93, c = Math.cos(Math.toRadians((a.lat + b.lat) / 2));
    double x = (lon - a.lon) * scale * c,
        y = (lat - a.lat) * scale,
        dx = (b.lon - a.lon) * scale * c,
        dy = (b.lat - a.lat) * scale;
    double t = Math.max(0, Math.min(1, (x * dx + y * dy) / (dx * dx + dy * dy)));
    return Math.hypot(x - t * dx, y - t * dy);
  }
}
