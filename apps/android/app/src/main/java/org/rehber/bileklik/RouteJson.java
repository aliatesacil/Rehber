package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Version-1 route file ({@code {"version":1,"name":…,"walked_and_reviewed":true,"points":[…]}}),
 * the format {@link RouteRecorder#toJson} writes and the "Rota dosyası seç" button reads. Parsing
 * is pure Java ({@link MiniJson}) so it is unit-tested; every route is checked by {@link Navigation}.
 */
public final class RouteJson {
  /** Larger files are refused before parsing (same limit as the old loader). */
  public static final int MAX_BYTES = 200_000;

  public static final class Route {
    public final String name;
    public final List<Navigation.Point> points;

    Route(String name, List<Navigation.Point> points) {
      this.name = name;
      this.points = Collections.unmodifiableList(new ArrayList<>(points));
    }
  }

  /** Throws IllegalArgumentException with a speakable Turkish reason. */
  public static Route parse(String json) {
    if (json == null || json.length() > MAX_BYTES)
      throw new IllegalArgumentException("Rota dosyası çok büyük veya boş.");
    Object root;
    try {
      root = MiniJson.parse(json);
    } catch (MiniJson.ParseException e) {
      throw new IllegalArgumentException("Rota dosyası bozuk: " + e.getMessage());
    }
    if (!(root instanceof Map)) throw new IllegalArgumentException("Rota dosyası bozuk.");
    Map<?, ?> o = (Map<?, ?>) root;
    if (intField(o, "version") != 1 || !boolField(o, "walked_and_reviewed"))
      throw new IllegalArgumentException("Rota yürünerek kontrol edilmiş olmalı.");
    Object pts = o.get("points");
    if (!(pts instanceof List)) throw new IllegalArgumentException("Rotada nokta listesi yok.");
    List<?> list = (List<?>) pts;
    if (list.size() > 500) throw new IllegalArgumentException("Rota 2–500 nokta içermeli.");
    ArrayList<Navigation.Point> points = new ArrayList<>(list.size());
    for (Object item : list) {
      if (!(item instanceof Map)) throw new IllegalArgumentException("Rota noktası bozuk.");
      Map<?, ?> v = (Map<?, ?>) item;
      points.add(
          new Navigation.Point(
              doubleField(v, "lat"),
              doubleField(v, "lon"),
              stringField(v, "instruction"),
              intField(v, "cue")));
    }
    new Navigation(points); // spacing, arrival and count rules
    String name = stringField(o, "name").trim();
    return new Route(name.isEmpty() ? "Adsız rota" : name, points);
  }

  public static String write(String name, List<Navigation.Point> points) {
    StringBuilder sb = new StringBuilder(256 + points.size() * 96);
    sb.append("{\n  \"version\": 1,\n  \"name\": ").append(MiniJson.quote(name)).append(",\n");
    sb.append("  \"walked_and_reviewed\": true,\n  \"points\": [\n");
    for (int i = 0; i < points.size(); i++) {
      Navigation.Point p = points.get(i);
      sb.append("    {\"lat\": ").append(String.format(Locale.US, "%.7f", p.lat));
      sb.append(", \"lon\": ").append(String.format(Locale.US, "%.7f", p.lon));
      sb.append(", \"instruction\": ").append(MiniJson.quote(p.instruction));
      sb.append(", \"cue\": ").append(p.cue).append('}');
      sb.append(i + 1 < points.size() ? ",\n" : "\n");
    }
    return sb.append("  ]\n}\n").toString();
  }

  private static Object field(Map<?, ?> o, String key) {
    Object v = o.get(key);
    if (v == null || v == MiniJson.NULL) throw new IllegalArgumentException("Rotada '" + key + "' yok.");
    return v;
  }

  private static double doubleField(Map<?, ?> o, String key) {
    Object v = field(o, key);
    if (v instanceof Double) return (Double) v;
    if (v instanceof String) {
      try {
        return Double.parseDouble(((String) v).trim());
      } catch (NumberFormatException ignored) {
        // falls through
      }
    }
    throw new IllegalArgumentException("Rotada '" + key + "' sayı değil.");
  }

  private static int intField(Map<?, ?> o, String key) {
    double d = doubleField(o, key);
    if (d != Math.rint(d) || Math.abs(d) > 1_000_000)
      throw new IllegalArgumentException("Rotada '" + key + "' tam sayı değil.");
    return (int) d;
  }

  private static boolean boolField(Map<?, ?> o, String key) {
    Object v = o.get(key);
    return Boolean.TRUE.equals(v) || "true".equals(v);
  }

  private static String stringField(Map<?, ?> o, String key) {
    Object v = field(o, key);
    if (v instanceof String) return (String) v;
    throw new IllegalArgumentException("Rotada '" + key + "' metin değil.");
  }

  private RouteJson() {}
}
