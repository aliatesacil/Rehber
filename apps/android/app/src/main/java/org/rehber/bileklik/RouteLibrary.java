package org.rehber.bileklik;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.text.Collator;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Named routes kept on this phone: one version-1 JSON file per route in app-private storage
 * ({@code files/routes/route-N.json}, not backed up; see {@code allowBackup="false"}). Plain
 * {@link File} I/O so it runs in unit tests; call it off the main thread.
 *
 * <p>Writes are atomic (temporary file, then rename). Names are cleaned, kept unique ("Ev (2)")
 * and at most {@link #MAX_NAME} characters. Ids never come from the user, so no path can escape
 * the folder.
 */
public final class RouteLibrary {
  public static final int MAX_ROUTES = 100;
  public static final int MAX_NAME = 60;
  private static final Pattern ID = Pattern.compile("route-([0-9]{1,9})");
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  public static final class Entry {
    public final String id;
    public final String name;
    public final int points;
    public final long modifiedMs;

    Entry(String id, String name, int points, long modifiedMs) {
      this.id = id;
      this.name = name;
      this.points = points;
      this.modifiedMs = modifiedMs;
    }

    /** "Ev - market • 14 nokta" */
    public String label() {
      return name + " • " + points + " nokta";
    }
  }

  private final File dir;

  public RouteLibrary(File dir) {
    this.dir = dir;
  }

  /** Trimmed, single-spaced, control characters removed, at most {@link #MAX_NAME} characters. */
  public static String cleanName(String raw) {
    if (raw == null) return "";
    StringBuilder sb = new StringBuilder();
    boolean space = false;
    for (int i = 0; i < raw.length(); i++) {
      char c = raw.charAt(i);
      if (Character.isWhitespace(c) || Character.isISOControl(c) || c == '\u00A0') {
        space = sb.length() > 0;
        continue;
      }
      if (space) sb.append(' ');
      space = false;
      sb.append(c);
    }
    String s = sb.toString();
    if (s.length() > MAX_NAME) s = s.substring(0, MAX_NAME).trim();
    return s;
  }

  /** A file name for "Dosyaya aktar": ASCII, no spaces, ends in .json. */
  public static String fileNameFor(String name) {
    String s = cleanName(name).toLowerCase(TR);
    StringBuilder out = new StringBuilder("rehber-rota-");
    int start = out.length();
    String from = "çğıöşüâîû", to = "cgiosuaiu";
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      int k = from.indexOf(c);
      if (k >= 0) c = to.charAt(k);
      if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) out.append(c);
      else if (out.length() > start && out.charAt(out.length() - 1) != '-') out.append('-');
    }
    while (out.length() > start && out.charAt(out.length() - 1) == '-') out.setLength(out.length() - 1);
    if (out.length() == start) out.append("kayit");
    return out.append(".json").toString();
  }

  public synchronized List<Entry> list() {
    ArrayList<Entry> out = new ArrayList<>();
    File[] files = dir.listFiles();
    if (files == null) return out;
    for (File f : files) {
      String id = idOf(f);
      if (id == null) continue;
      try {
        RouteJson.Route r = RouteJson.parse(read(f));
        out.add(new Entry(id, r.name, r.points.size(), f.lastModified()));
      } catch (IOException | IllegalArgumentException ignored) {
        // A damaged file is skipped, never shown as a usable route.
      }
    }
    Collator c = Collator.getInstance(TR);
    Collections.sort(out, (a, b) -> {
      int byName = c.compare(a.name, b.name);
      return byName != 0 ? byName : a.id.compareTo(b.id);
    });
    return out;
  }

  /** Saves a checked route under a unique name; throws IllegalArgumentException (Turkish). */
  public synchronized Entry save(String name, List<Navigation.Point> points) throws IOException {
    new Navigation(points);
    String clean = cleanName(name);
    if (clean.isEmpty()) throw new IllegalArgumentException("Rotaya bir ad ver.");
    List<Entry> existing = list();
    if (existing.size() >= MAX_ROUTES)
      throw new IllegalArgumentException(
          "En fazla " + MAX_ROUTES + " rota saklanır. Önce eski bir rotayı sil.");
    String unique = uniqueName(clean, existing, null);
    if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("Rota klasörü açılamadı.");
    String id = "route-" + (maxNumber() + 1);
    File f = new File(dir, id + ".json");
    writeAtomically(f, RouteJson.write(unique, points));
    return new Entry(id, unique, points.size(), f.lastModified());
  }

  public synchronized RouteJson.Route load(String id) throws IOException {
    return RouteJson.parse(read(fileOf(id)));
  }

  /** The stored JSON, for writing to a user-chosen document. */
  public synchronized String exportJson(String id) throws IOException {
    String json = read(fileOf(id));
    RouteJson.parse(json); // never export a damaged file
    return json;
  }

  public synchronized Entry rename(String id, String newName) throws IOException {
    File f = fileOf(id);
    RouteJson.Route r = RouteJson.parse(read(f));
    String clean = cleanName(newName);
    if (clean.isEmpty()) throw new IllegalArgumentException("Yeni ad boş olamaz.");
    String unique = uniqueName(clean, list(), id);
    writeAtomically(f, RouteJson.write(unique, r.points));
    return new Entry(id, unique, r.points.size(), f.lastModified());
  }

  public synchronized boolean delete(String id) {
    try {
      return fileOf(id).delete();
    } catch (IOException e) {
      return false;
    }
  }

  // ---- internals ------------------------------------------------------------------------------

  private static String uniqueName(String name, List<Entry> existing, String exceptId) {
    String candidate = name;
    for (int n = 2; taken(candidate, existing, exceptId); n++) {
      String suffix = " (" + n + ")";
      String base = name.length() + suffix.length() > MAX_NAME
          ? name.substring(0, MAX_NAME - suffix.length()).trim()
          : name;
      candidate = base + suffix;
    }
    return candidate;
  }

  private static boolean taken(String name, List<Entry> existing, String exceptId) {
    for (Entry e : existing)
      if (!e.id.equals(exceptId) && e.name.toLowerCase(TR).equals(name.toLowerCase(TR))) return true;
    return false;
  }

  private int maxNumber() {
    int max = 0;
    File[] files = dir.listFiles();
    if (files != null)
      for (File f : files) {
        String id = idOf(f);
        if (id != null) max = Math.max(max, Integer.parseInt(id.substring(6)));
      }
    return max;
  }

  private static String idOf(File f) {
    String n = f.getName();
    if (!n.endsWith(".json")) return null;
    String id = n.substring(0, n.length() - 5);
    return ID.matcher(id).matches() ? id : null;
  }

  private File fileOf(String id) throws IOException {
    Matcher m = id == null ? null : ID.matcher(id);
    if (m == null || !m.matches()) throw new IOException("Geçersiz rota kimliği.");
    File f = new File(dir, id + ".json");
    if (!f.isFile()) throw new IOException("Rota bulunamadı.");
    return f;
  }

  private static String read(File f) throws IOException {
    if (f.length() > RouteJson.MAX_BYTES) throw new IOException("Rota dosyası çok büyük.");
    try (InputStream in = new FileInputStream(f)) {
      ByteArrayOutputStream out = new ByteArrayOutputStream();
      byte[] buf = new byte[8192];
      int n;
      while ((n = in.read(buf)) != -1) {
        out.write(buf, 0, n);
        if (out.size() > RouteJson.MAX_BYTES) throw new IOException("Rota dosyası çok büyük.");
      }
      return new String(out.toByteArray(), StandardCharsets.UTF_8);
    }
  }

  private static void writeAtomically(File target, String content) throws IOException {
    File tmp = new File(target.getParentFile(), target.getName() + ".tmp");
    try (OutputStream out = new FileOutputStream(tmp)) {
      out.write(content.getBytes(StandardCharsets.UTF_8));
      if (out instanceof FileOutputStream) ((FileOutputStream) out).getFD().sync();
    }
    if (!tmp.renameTo(target)) {
      //noinspection ResultOfMethodCallIgnored
      tmp.delete();
      throw new IOException("Rota kaydedilemedi.");
    }
  }
}
