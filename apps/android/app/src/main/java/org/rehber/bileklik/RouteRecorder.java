package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * Guided waypoint recorder for a sighted companion or O&amp;M instructor walking a route.
 * Enforces the same accuracy (<= 12 m) and waypoint spacing (25–200 m) rules as {@link Navigation}
 * and exports version-1 JSON that can be immediately loaded, shared, or uploaded via USB.
 */
public final class RouteRecorder {
  public static final float MAX_ACCURACY_M = 12.0f;
  public static final double MIN_STEP_M = 25.0;
  public static final double MAX_STEP_M = 200.0;

  private final ArrayList<Navigation.Point> draft = new ArrayList<>();

  public static String defaultInstruction(int cue) {
    switch (cue) {
      case Protocol.LEFT:
        return "Sola dön.";
      case Protocol.RIGHT:
        return "Sağa dön.";
      case Protocol.STRAIGHT:
        return "Düz devam et.";
      case Protocol.ARRIVED:
        return "Hedefe ulaştın.";
      default:
        throw new IllegalArgumentException("Geçersiz yön kodu");
    }
  }

  /**
   * The spoken instruction for a waypoint with the companion's optional note: "Sola dön. Fırının
   * önündeki yaya geçidi." The note is phone-side only (the wristband's RBR2 route carries cues,
   * not text); the phone speaks it when the walker reaches the point. At most 250 characters.
   */
  public static String instructionWithNote(int cue, String note) {
    String base = defaultInstruction(cue);
    String clean = note == null ? "" : note.replaceAll("[\\s\\u00A0]+", " ").trim();
    if (clean.isEmpty()) return base;
    char last = clean.charAt(clean.length() - 1);
    if (last != '.' && last != '!' && last != '?') clean += ".";
    clean = clean.substring(0, 1).toUpperCase(Locale.forLanguageTag("tr-TR")) + clean.substring(1);
    String out = base + " " + clean;
    return out.length() <= 250 ? out : out.substring(0, 249).trim() + "…";
  }

  /**
   * Appends one walked waypoint. Throws {@link IllegalArgumentException} with a spoken Turkish
   * explanation when GPS accuracy, waypoint spacing, or arrival order is invalid.
   */
  public Navigation.Point addWaypoint(
      double lat, double lon, float accuracy, int cue, String customInstruction) {
    if (!Double.isFinite(lat) || !Double.isFinite(lon) || Math.abs(lat) > 85 || Math.abs(lon) > 180)
      throw new IllegalArgumentException("Geçerli konum alınamadı.");
    if (!Float.isFinite(accuracy) || accuracy <= 0 || accuracy > MAX_ACCURACY_M)
      throw new IllegalArgumentException(
          "GPS doğruluğu yetersiz ("
              + (Float.isFinite(accuracy) ? Math.round(accuracy) + " metre" : "bilinmiyor")
              + "). 12 metre altına inmesini bekle.");
    if (draft.size() >= 500)
      throw new IllegalArgumentException("En fazla 500 nokta kaydedilebilir.");
    if (!draft.isEmpty() && draft.get(draft.size() - 1).cue == Protocol.ARRIVED)
      throw new IllegalArgumentException(
          "Varış noktası eklendi. Yeni nokta için önce son noktayı geri al.");
    if (draft.isEmpty() && cue != Protocol.STRAIGHT)
      throw new IllegalArgumentException(
          "İlk nokta başlangıç (Düz) olmalı. Önce Nokta: Düz düğmesine bas.");
    if (!draft.isEmpty()) {
      Navigation.Point prev = draft.get(draft.size() - 1);
      double d = Navigation.distance(prev.lat, prev.lon, lat, lon);
      if (d < MIN_STEP_M)
        throw new IllegalArgumentException(
            "Önceki noktaya mesafe " + Math.round(d) + " metre. En az 25 metre yürü.");
      if (d > MAX_STEP_M)
        throw new IllegalArgumentException(
            "Önceki noktaya mesafe "
                + Math.round(d)
                + " metre. En fazla 200 metre aralıklı olmalı.");
    }
    String text =
        customInstruction == null || customInstruction.trim().isEmpty()
            ? defaultInstruction(cue)
            : customInstruction.trim();
    Navigation.Point point = new Navigation.Point(lat, lon, text, cue);
    draft.add(point);
    return point;
  }

  public Navigation.Point undoLast() {
    if (draft.isEmpty()) return null;
    return draft.remove(draft.size() - 1);
  }

  public void clear() {
    draft.clear();
  }

  public int size() {
    return draft.size();
  }

  public List<Navigation.Point> points() {
    return Collections.unmodifiableList(new ArrayList<>(draft));
  }

  public boolean isComplete() {
    return draft.size() >= 2 && draft.get(draft.size() - 1).cue == Protocol.ARRIVED;
  }

  /** Validates the draft against {@link Navigation} and {@link RouteBinary} safety rules. */
  public List<Navigation.Point> finish() {
    if (!isComplete())
      throw new IllegalArgumentException(
          "Rotayı bitirmek için en az 2 nokta ve sonda Varış noktası gerekli.");
    new Navigation(draft);
    if (draft.size() <= 100) RouteBinary.encode(draft);
    return points();
  }

  /** Distance in meters from the last recorded waypoint, or -1 if no waypoint exists yet. */
  public double distanceFromLast(double lat, double lon) {
    if (draft.isEmpty() || !Double.isFinite(lat) || !Double.isFinite(lon)) return -1;
    Navigation.Point prev = draft.get(draft.size() - 1);
    return Navigation.distance(prev.lat, prev.lon, lat, lon);
  }

  /** Pure-Java version-1 route JSON matching {@link MainActivity}'s loader contract. */
  public String toJson(String routeName) {
    List<Navigation.Point> ready = finish();
    String name =
        routeName == null || routeName.trim().isEmpty() ? "Kaydedilen rota" : routeName.trim();
    StringBuilder sb = new StringBuilder(256 + ready.size() * 96);
    sb.append("{\n");
    sb.append("  \"version\": 1,\n");
    sb.append("  \"name\": \"").append(escapeJson(name)).append("\",\n");
    sb.append("  \"walked_and_reviewed\": true,\n");
    sb.append("  \"points\": [\n");
    for (int i = 0; i < ready.size(); i++) {
      Navigation.Point p = ready.get(i);
      sb.append("    {");
      sb.append("\"lat\": ").append(String.format(Locale.US, "%.7f", p.lat)).append(", ");
      sb.append("\"lon\": ").append(String.format(Locale.US, "%.7f", p.lon)).append(", ");
      sb.append("\"instruction\": \"").append(escapeJson(p.instruction)).append("\", ");
      sb.append("\"cue\": ").append(p.cue);
      sb.append("}").append(i + 1 < ready.size() ? ",\n" : "\n");
    }
    sb.append("  ]\n");
    sb.append("}\n");
    return sb.toString();
  }

  private static String escapeJson(String s) {
    StringBuilder out = new StringBuilder(s.length() + 8);
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      switch (c) {
        case '"':
          out.append("\\\"");
          break;
        case '\\':
          out.append("\\\\");
          break;
        case '\n':
          out.append("\\n");
          break;
        case '\r':
          out.append("\\r");
          break;
        case '\t':
          out.append("\\t");
          break;
        default:
          if (c < 0x20) out.append(String.format(Locale.US, "\\u%04x", (int) c));
          else out.append(c);
      }
    }
    return out.toString();
  }
}
