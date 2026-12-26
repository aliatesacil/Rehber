package org.rehber.bileklik;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * "Ad verdiğim eşyalar": the user's own name for a thing, found again by the barcode or QR code on
 * it. Two jars that feel the same become "tuz" and "şeker"; any code will do, also one cut from
 * another package and taped on. Only the product number is kept as the key; of every other code
 * only a one-way hash, so a Wi-Fi password in a QR code is never written down. The file stays on
 * this phone. Pure Java, unit-tested.
 */
final class LabelBook {
  static final String FILE = "adlar.json";
  static final int MAX_NAME = 60;
  static final int MAX_ITEMS = 1000;
  static final String OFFER = "Ad vermek için Konuş düğmesine basıp bunun adı de, adını söyle.";
  /** What a printed sticker carries before its random code (scripts/android/esya_etiketi.py). */
  static final String STICKER = "REHBER ETIKET ";
  static final String BLANK = "Boş etiket.";
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  static final class Entry {
    final String key;
    final String name;

    Entry(String key, String name) {
      this.key = key;
      this.name = name;
    }
  }

  private final File dir;
  private final Map<String, String> names = new LinkedHashMap<>();

  LabelBook(File dir) {
    this.dir = dir;
    File f = new File(dir, FILE);
    if (!f.isFile()) return;
    try {
      Object o = MiniJson.parse(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
      if (!(o instanceof Map)) throw new IOException("not an object");
      for (Map.Entry<?, ?> e : ((Map<?, ?>) o).entrySet())
        if (e.getValue() instanceof String) names.put(String.valueOf(e.getKey()), (String) e.getValue());
    } catch (IOException | MiniJson.ParseException | RuntimeException e) {
      names.clear();
      try {
        Files.move(f.toPath(), new File(dir, FILE + ".bozuk").toPath(), StandardCopyOption.REPLACE_EXISTING);
      } catch (IOException ignored) {
        // Reading still works with an empty book.
      }
    }
  }

  /**
   * What identifies the thing: the product number of a shop or medicine code (the next box has the
   * same), else a hash of the code; null when there is nothing to remember.
   */
  static String keyOf(String payload) {
    if (payload == null || payload.trim().isEmpty()) return null;
    String s = payload.trim();
    Gs1Code.Fields f = null;
    try {
      f = Gs1Code.parse(s, LocalDate.of(2000, 1, 1)); // the date plays no part in the number
    } catch (RuntimeException ignored) {
      // not a readable product code: the hash serves
    }
    if (f != null && f.gtin != null && f.gtinOk) return "gtin:" + f.gtin;
    if (s.startsWith(Gs1Code.EAN13_PREFIX) || s.startsWith(Gs1Code.EAN8_PREFIX)) {
      String d = s.substring(3).replaceAll("\\D", "");
      if (!d.isEmpty() && d.length() <= 14) return "gtin:" + "0".repeat(14 - d.length()) + d;
    }
    try {
      byte[] h = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
      StringBuilder b = new StringBuilder("kod:");
      for (int i = 0; i < 16; i++) b.append(String.format(Locale.ROOT, "%02x", h[i]));
      return b.toString();
    } catch (NoSuchAlgorithmException e) {
      return null;
    }
  }

  synchronized String nameOf(String key) {
    return key == null ? null : names.get(key);
  }

  synchronized List<Entry> all() {
    List<Entry> out = new ArrayList<>();
    for (Map.Entry<String, String> e : names.entrySet()) out.add(new Entry(e.getKey(), e.getValue()));
    java.text.Collator c = java.text.Collator.getInstance(TR);
    out.sort((a, b) -> c.compare(a.name, b.name));
    return out;
  }

  /** False when there is nothing to name, no name, a full book, or the file cannot be written. */
  synchronized boolean put(String key, String name) {
    String clean = RouteLibrary.cleanName(name);
    if (key == null || clean.isEmpty() || (!names.containsKey(key) && names.size() >= MAX_ITEMS)) return false;
    if (clean.length() > MAX_NAME) clean = clean.substring(0, MAX_NAME).trim();
    String old = names.put(key, clean);
    if (save()) return true;
    if (old == null) names.remove(key);
    else names.put(key, old);
    return false;
  }

  synchronized boolean remove(String key) {
    String old = names.remove(key);
    if (old == null) return false;
    if (save()) return true;
    names.put(key, old);
    return false;
  }

  private boolean save() {
    try {
      if (!dir.isDirectory() && !dir.mkdirs()) return false;
      File tmp = new File(dir, FILE + ".yeni");
      Files.write(tmp.toPath(), MiniJson.write(names).getBytes(StandardCharsets.UTF_8));
      Files.move(tmp.toPath(), new File(dir, FILE).toPath(), StandardCopyOption.REPLACE_EXISTING);
      return true;
    } catch (IOException | RuntimeException e) {
      return false;
    }
  }

  /** The user's name first and marked as theirs; the printed facts follow. */
  static String speech(String name, String printed) {
    String p = printed == null ? "" : printed.trim();
    if (name == null) return (p + " " + OFFER).trim();
    if (p.equals(BLANK)) return "Senin verdiğin ad: " + name + ".";
    return ("Senin verdiğin ad: " + name + ". " + p).trim();
  }

  private static final Pattern[] NAMING = {
    Pattern.compile("^bunun ad[ıi] (.+?)(?: olsun)?$"),
    Pattern.compile("^bun[au] (.+?) (?:ad[ıi]n[ıi] ver|ad[ıi]n[ıi] koy|diye kaydet|de)$"),
  };

  /** "Bunun adı salça", "buna salça de", "bunu salça diye kaydet" → "salça"; else null. */
  static String nameIn(String spoken) {
    if (spoken == null) return null;
    String s = spoken.trim().replaceAll("[.!?…]+$", "").replaceAll("[,\\s]+", " ").toLowerCase(TR);
    for (Pattern p : NAMING) {
      Matcher m = p.matcher(s);
      if (!m.matches()) continue;
      String name = RouteLibrary.cleanName(m.group(1));
      if (name.isEmpty() || name.matches("ne|nedir|ne ki|neydi|var m[ıi]|ne olsun")) return null;
      return name;
    }
    return null;
  }
}
