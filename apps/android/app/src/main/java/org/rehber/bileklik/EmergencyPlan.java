package org.rehber.bileklik;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;

/**
 * Pure-logic emergency (SOS / confirmed fall) plan: who to text, what to say, when to send, and
 * how to report the outcome. The Android side only reads sensors, shows the countdown and calls
 * {@code SmsManager}; every decision lives here and is unit-tested.
 *
 * <ul>
 *   <li>Up to {@link #MAX_CONTACTS} contacts, normalised to E.164. Turkish numbers must be mobile
 *       (5xx) because landlines cannot receive SMS; short codes such as 112 are refused (use the
 *       dial action instead, which never places the call by itself).
 *   <li>Countdown length depends on {@link UserProfile} and the reason; a manual SOS from a child
 *       or senior profile needs an explicit confirmation first (existing rule), a confirmed fall
 *       never does, because the user may be unable to answer.
 *   <li>Duplicate triggers within a minute are merged; a fall after a manual SOS is new
 *       information and goes out. At most {@link #MAX_SENDS_PER_HOUR} automatic sends per hour.
 * </ul>
 */
public final class EmergencyPlan {
  public static final int MAX_CONTACTS = 3;
  public static final long DEDUPE_WINDOW_MS = 60_000L;
  public static final int MAX_SENDS_PER_HOUR = 5;
  public static final long STALE_FIX_MS = 10 * 60_000L;
  private static final Locale TR = Locale.forLanguageTag("tr-TR");
  private static final String[] ORDINALS = {"birinci", "ikinci", "üçüncü"};

  public enum Reason {
    MANUAL_SOS(1, "Kullanıcı acil yardım istedi"),
    BRACELET_SOS(1, "Bileklikteki acil yardım düğmesine basıldı"),
    FALL_CONFIRMED(2, "Bileklik düşme algıladı ve kullanıcı uyarıyı iptal etmedi");

    public final int severity;
    public final String messageLine;

    Reason(int severity, String messageLine) {
      this.severity = severity;
      this.messageLine = messageLine;
    }
  }

  // ---- Phone numbers -----------------------------------------------------------------------

  /** E.164 form ("+905321234567"), or null when the input cannot receive an emergency SMS. */
  public static String normalize(String raw) {
    String d = digitsOnly(raw);
    if (d == null) return null;
    boolean plus = d.startsWith("+");
    if (plus) d = d.substring(1);
    if (!plus && d.startsWith("00")) {
      plus = true;
      d = d.substring(2);
    }
    if (plus) {
      if (d.startsWith("90")) return turkishMobile(d.substring(2));
      if (d.length() >= 8 && d.length() <= 15 && d.charAt(0) != '0') return "+" + d;
      return null;
    }
    if (d.startsWith("0")) return turkishMobile(d.substring(1));
    if (d.length() == 10) return turkishMobile(d);
    if (d.length() == 12 && d.startsWith("90")) return turkishMobile(d.substring(2));
    return null;
  }

  /** Keeps digits and one leading '+'; null if letters or other symbols are present. */
  private static String digitsOnly(String raw) {
    if (raw == null) return null;
    StringBuilder sb = new StringBuilder();
    String s = raw.trim();
    for (int i = 0; i < s.length(); i++) {
      char c = s.charAt(i);
      if (c >= '0' && c <= '9') sb.append(c);
      else if (c == '+' && sb.length() == 0) sb.append(c);
      else if (c == ' ' || c == '-' || c == '(' || c == ')' || c == '.' || c == '/' || c == ' ')
        continue;
      else return null;
    }
    return sb.length() == 0 || sb.toString().equals("+") ? null : sb.toString();
  }

  private static String turkishMobile(String national) {
    return national.length() == 10 && national.charAt(0) == '5' ? "+90" + national : null;
  }

  /** Turkish explanation of why {@code raw} was refused, or null when it is valid. */
  public static String problem(String raw) {
    if (normalize(raw) != null) return null;
    String d = digitsOnly(raw);
    if (d == null) {
      return raw == null || raw.trim().isEmpty()
          ? "Numara boş. Örnek: 0532 123 45 67."
          : "Numarada yalnız rakam olmalı. Örnek: 0532 123 45 67.";
    }
    String bare = d.replace("+", "");
    if (bare.length() <= 4) {
      return "Kısa acil numaralara SMS gönderilmez. 112 için 112'yi ara komutunu kullan.";
    }
    String national =
        bare.startsWith("90") && bare.length() == 12
            ? bare.substring(2)
            : bare.startsWith("0") && bare.length() == 11 ? bare.substring(1) : bare;
    if (national.length() == 10 && national.charAt(0) != '5') {
      return "Bu sabit hat veya özel bir numara; SMS için cep numarası gir. Örnek: 0532 123 45 67.";
    }
    return "Numara geçersiz. 0 ile başlayan 11 haneli cep numarası gir, örneğin 0532 123 45 67.";
  }

  /** "0532 123 45 67" for Turkish numbers, "+49 301 234 567" style groups otherwise. */
  public static String display(String e164) {
    if (isTurkish(e164)) {
      String n = e164.substring(3);
      return "0" + n.substring(0, 3) + " " + n.substring(3, 6) + " " + n.substring(6, 8) + " "
          + n.substring(8, 10);
    }
    return "+" + String.join(" ", groups(e164 == null ? "" : e164.replace("+", ""), 3));
  }

  /** Digit-grouped for TTS ("0, 532, 123, 45, 67" is read as "sıfır, beş yüz otuz iki, …"). */
  public static String spoken(String e164) {
    if (isTurkish(e164)) {
      String n = e164.substring(3);
      return "0, " + n.substring(0, 3) + ", " + n.substring(3, 6) + ", " + n.substring(6, 8) + ", "
          + n.substring(8, 10);
    }
    return "artı, " + String.join(", ", groups(e164 == null ? "" : e164.replace("+", ""), 3));
  }

  private static boolean isTurkish(String e164) {
    return e164 != null && e164.startsWith("+90") && e164.length() == 13;
  }

  private static List<String> groups(String digits, int size) {
    ArrayList<String> out = new ArrayList<>();
    for (int i = 0; i < digits.length(); i += size)
      out.add(digits.substring(i, Math.min(digits.length(), i + size)));
    return out;
  }

  /**
   * Turns a dictated number into digits. Recognisers usually return digits already; spoken
   * single digits ("sıfır beş üç iki …") are mapped. Compound numbers ("beş yüz otuz iki") are
   * refused (null) rather than guessed, so a wrong number is never stored.
   */
  public static String digitsFromSpeech(String spoken) {
    if (spoken == null) return null;
    StringBuilder sb = new StringBuilder();
    for (String w : spoken.toLowerCase(TR).split("[\\s,;]+")) {
      if (w.isEmpty()) continue;
      String digit = digitWord(w);
      if (digit != null) {
        sb.append(digit);
        continue;
      }
      String clean = w.replaceAll("[\\-().]", "");
      if (clean.matches("\\+?[0-9]+")) {
        sb.append(clean);
        continue;
      }
      return null;
    }
    return sb.length() == 0 ? null : sb.toString();
  }

  private static String digitWord(String w) {
    switch (w) {
      case "sıfır":
      case "sifir":
        return "0";
      case "bir":
        return "1";
      case "iki":
        return "2";
      case "üç":
      case "uc":
        return "3";
      case "dört":
      case "dort":
        return "4";
      case "beş":
      case "bes":
        return "5";
      case "altı":
      case "alti":
        return "6";
      case "yedi":
        return "7";
      case "sekiz":
        return "8";
      case "dokuz":
        return "9";
      case "artı":
      case "arti":
        return "+";
      default:
        return null;
    }
  }

  // ---- Contact list ------------------------------------------------------------------------

  /** Stored as "|"-separated E.164 numbers; invalid or duplicate entries are dropped. */
  public static List<String> parseStored(String stored) {
    ArrayList<String> out = new ArrayList<>();
    if (stored == null) return out;
    for (String part : stored.split("\\|")) {
      String n = normalize(part);
      if (n != null && !out.contains(n) && out.size() < MAX_CONTACTS) out.add(n);
    }
    return out;
  }

  public static String serialize(List<String> contacts) {
    return contacts == null ? "" : String.join("|", contacts);
  }

  public static final class Change {
    public final boolean ok;
    public final List<String> contacts;
    public final String message;

    Change(boolean ok, List<String> contacts, String message) {
      this.ok = ok;
      this.contacts = Collections.unmodifiableList(new ArrayList<>(contacts));
      this.message = message;
    }
  }

  public static Change add(List<String> current, String raw) {
    List<String> list = current == null ? new ArrayList<>() : current;
    String n = normalize(raw);
    if (n == null) return new Change(false, list, problem(raw));
    if (list.contains(n)) return new Change(false, list, "Bu numara zaten kayıtlı: " + spoken(n) + ".");
    if (list.size() >= MAX_CONTACTS) {
      return new Change(false, list, "En fazla 3 acil kişi kaydedilebilir. Önce birini sil.");
    }
    ArrayList<String> next = new ArrayList<>(list);
    next.add(n);
    return new Change(
        true, next, "Eklendi: " + spoken(n) + ". Kayıtlı acil kişi sayısı " + next.size() + ".");
  }

  public static Change remove(List<String> current, String e164) {
    List<String> list = current == null ? new ArrayList<>() : current;
    if (!list.contains(e164)) return new Change(false, list, "Bu numara listede yok.");
    ArrayList<String> next = new ArrayList<>(list);
    next.remove(e164);
    return new Change(
        true, next, "Silindi: " + spoken(e164) + ". Kalan acil kişi sayısı " + next.size() + ".");
  }

  public static String listSpeech(List<String> contacts) {
    if (contacts == null || contacts.isEmpty()) {
      return "Kayıtlı acil kişi yok. Acil kişi ekle diyerek ya da Acil kişiler ekranından cep"
          + " numarası ekleyebilirsin.";
    }
    StringBuilder sb = new StringBuilder("Kayıtlı acil kişiler: ");
    for (int i = 0; i < contacts.size(); i++) {
      if (i > 0) sb.append("; ");
      sb.append(ORDINALS[Math.min(i, ORDINALS.length - 1)]).append(", ").append(spoken(contacts.get(i)));
    }
    return sb.append('.').toString();
  }

  // ---- Timing ------------------------------------------------------------------------------

  /** Existing rule: child and senior profiles confirm a manual SOS; falls and bracelet SOS do not. */
  public static boolean requiresConfirmation(UserProfile profile, Reason reason) {
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    return reason == Reason.MANUAL_SOS && p.confirmDestructiveOrSos;
  }

  /** Seconds the user has to cancel before the message goes out. */
  /** Longest countdown the accessibility timeout may ask for: an emergency must not wait long. */
  public static final int MAX_ACCESSIBLE_COUNTDOWN_S = 30;

  /**
   * The countdown with the user's "time to take action" setting ({@code
   * AccessibilityManager.getRecommendedTimeoutMillis}), only for a confirmed fall — the one SOS the
   * user did not start: never shorter, at most {@link #MAX_ACCESSIBLE_COUNTDOWN_S}. A deliberate
   * SOS (button, voice, bracelet chord) keeps its own seconds; no countdown stays no countdown.
   */
  public static int accessibleCountdown(Reason reason, int seconds, long recommendedMs) {
    if (reason != Reason.FALL_CONFIRMED || seconds <= 0) return seconds;
    long wanted = (recommendedMs + 999) / 1000;
    return (int) Math.max(seconds, Math.min(MAX_ACCESSIBLE_COUNTDOWN_S, wanted));
  }

  public static int countdownSeconds(UserProfile profile, Reason reason) {
    UserProfile p = profile == null ? UserProfile.STANDARD : profile;
    switch (reason) {
      case FALL_CONFIRMED:
        // The bracelet already ran its own "are you OK?" window; seniors get longer to react.
        return p == UserProfile.SENIOR ? 10 : p == UserProfile.EXPERT ? 5 : 8;
      case BRACELET_SOS:
        return p == UserProfile.SENIOR ? 8 : p == UserProfile.EXPERT ? 3 : 5;
      case MANUAL_SOS:
      default:
        if (requiresConfirmation(p, reason)) return 0; // the confirmation was the guard
        return p == UserProfile.EXPERT ? 3 : 5;
    }
  }

  /**
   * … and when nobody was asked, because the screen is dark: then the countdown is the guard of a
   * child's or senior's own SOS too, as long as for the SOS of the wristband, which asks nothing.
   */
  public static int countdownSeconds(UserProfile profile, Reason reason, boolean confirmed) {
    return countdownSeconds(
        profile, confirmed || !requiresConfirmation(profile, reason) ? reason : Reason.BRACELET_SOS);
  }

  public enum Channel {
    SMS,
    SHARE_SHEET
  }

  public static Channel channel(int contactCount, boolean smsPermission, boolean canSendSms) {
    return contactCount > 0 && smsPermission && canSendSms ? Channel.SMS : Channel.SHARE_SHEET;
  }

  /** Why the share sheet is used instead of SMS (empty when SMS will be used). */
  public static String fallbackSpeech(int contactCount, boolean smsPermission, boolean canSendSms) {
    if (contactCount <= 0) {
      return "Kayıtlı acil kişi yok, paylaşım ekranı açılıyor. Kişi eklemek için acil kişi ekle de.";
    }
    if (!canSendSms) {
      return "Bu telefon şu an SMS gönderemiyor veya SIM kart hazır değil; paylaşım ekranı"
          + " açılıyor.";
    }
    if (!smsPermission) return "SMS izni yok; paylaşım ekranı açılıyor.";
    return "";
  }

  public static String countdownSpeech(int seconds, Channel channel, int contactCount, Reason reason) {
    String head =
        reason == Reason.FALL_CONFIRMED
            ? "Düşme algılandı. "
            : reason == Reason.BRACELET_SOS ? "Bileklikten acil yardım istendi. " : "";
    String target =
        channel == Channel.SMS
            ? contactCount + " acil kişiye SMS gönderilecek"
            : "acil mesaj için paylaşım ekranı açılacak";
    if (seconds <= 0) return head + capitalize(target.replace("gönderilecek", "gönderiliyor")
        .replace("açılacak", "açılıyor")) + ".";
    return head + seconds + " saniye içinde " + target + "." + ON_SCREEN_CANCEL_HINT;
  }

  /** How to cancel on the main screen (button or voice); off screen see {@link HeadlessPolicy}. */
  static final String ON_SCREEN_CANCEL_HINT = " Vazgeçmek için İptal'e dokun ya da iptal de.";

  private static String capitalize(String s) {
    return s.isEmpty() ? s : s.substring(0, 1).toUpperCase(TR) + s.substring(1);
  }

  // ---- Message -----------------------------------------------------------------------------

  /** A location fix; accuracy NaN and age < 0 when unknown. */
  public static final class Fix {
    public final double lat;
    public final double lon;
    public final float accuracyM;
    public final long ageMs;

    public Fix(double lat, double lon, float accuracyM, long ageMs) {
      this.lat = lat;
      this.lon = lon;
      this.accuracyM = accuracyM;
      this.ageMs = ageMs;
    }

    public boolean isValid() {
      return !Double.isNaN(lat) && !Double.isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180;
    }

    /** Prefers the fresher fix; an accurate fix wins over a slightly fresher sloppy one. */
    public static Fix better(Fix a, Fix b) {
      if (a == null || !a.isValid()) return b != null && b.isValid() ? b : null;
      if (b == null || !b.isValid()) return a;
      long ageA = a.ageMs < 0 ? Long.MAX_VALUE / 2 : a.ageMs;
      long ageB = b.ageMs < 0 ? Long.MAX_VALUE / 2 : b.ageMs;
      if (Math.abs(ageA - ageB) <= 30_000L) {
        float accA = Float.isNaN(a.accuracyM) ? Float.MAX_VALUE : a.accuracyM;
        float accB = Float.isNaN(b.accuracyM) ? Float.MAX_VALUE : b.accuracyM;
        return accB < accA ? b : a;
      }
      return ageB < ageA ? b : a;
    }
  }

  public static String mapsLink(double lat, double lon) {
    return String.format(Locale.US, "https://maps.google.com/?q=%.6f,%.6f", lat, lon);
  }

  /** Turkish SMS text; multipart sending handles the length. */
  public static String compose(Reason reason, Fix fix, int batteryPercent, int hour, int minute) {
    StringBuilder sb = new StringBuilder();
    sb.append("ACİL DURUM (REHBER): ").append(reason.messageLine).append('.');
    sb.append(" Lütfen hemen arayın; ulaşamazsanız 112'yi arayın.\n");
    if (fix != null && fix.isValid()) {
      sb.append("Konum: ").append(mapsLink(fix.lat, fix.lon));
      ArrayList<String> notes = new ArrayList<>();
      if (!Float.isNaN(fix.accuracyM) && fix.accuracyM > 0)
        notes.add("doğruluk yaklaşık " + Math.round(fix.accuracyM) + " m");
      String age = agePhrase(fix.ageMs);
      if (!age.isEmpty()) notes.add(age);
      if (fix.ageMs > STALE_FIX_MS) notes.add("eski olabilir");
      if (!notes.isEmpty()) sb.append(" (").append(String.join(", ", notes)).append(')');
      sb.append('\n');
    } else {
      sb.append("Konum alınamadı.\n");
    }
    if (batteryPercent >= 0) sb.append("Telefon pili %").append(Math.min(100, batteryPercent)).append(". ");
    int m = Math.floorMod(minute, 60);
    sb.append("Saat ").append(Math.floorMod(hour, 24)).append(':').append(m < 10 ? "0" : "").append(m).append('.');
    return sb.toString();
  }

  static String agePhrase(long ageMs) {
    if (ageMs < 0) return "";
    if (ageMs < 60_000L) return "az önce";
    long min = ageMs / 60_000L;
    if (min < 60) return min + " dk önce";
    return (min / 60) + " sa önce";
  }

  // ---- Rate limit / dedupe -----------------------------------------------------------------

  public enum Decision {
    ALLOW,
    /** Same or lower severity already went out less than a minute ago. */
    DUPLICATE,
    /** Too many automatic sends this hour; hand over to the user-driven share sheet. */
    RATE_LIMITED
  }

  // ---- Bracelet cancel ----------------------------------------------------------------------

  /**
   * The PoC/assist firmware answers the phone's own STOP_ALL(7) command, and older versions also
   * STOP(5), with a STOPPED event (it runs the same stop routine as the physical button). A STOPPED
   * event this soon after the phone wrote a stop that is not acknowledged yet ({@link StopEcho}) is
   * that echo, not the wearer.
   */
  public static final long STOP_ECHO_WINDOW_MS = 2_000L;

  /**
   * True when a bracelet event means the wearer cancelled the running SOS / fall countdown.
   * FALL_CANCELLED always does. STOPPED (event 4, the physical STOP button) does too, because
   * once the bracelet has sent FALL_CONFIRMED its own pre-alarm is over and a STOP press is
   * reported only as STOPPED; it is ignored when it merely echoes a stop the phone sent
   * {@code msSincePhoneStop} ms ago (Long.MAX_VALUE when none is open), e.g. the STOP that ending
   * a route sends.
   */
  public static boolean braceletEventCancels(int eventId, long msSincePhoneStop) {
    if (eventId == Protocol.EVT_FALL_CANCELLED) return true;
    if (eventId != Protocol.EVT_STOPPED) return false;
    return msSincePhoneStop < 0 || msSincePhoneStop > STOP_ECHO_WINDOW_MS;
  }

  /**
   * Spoken (TTS, also with TalkBack, because a background app has no screen to announce on)
   * when the app is not on screen and no SMS can go out, so the share sheet cannot open either.
   * The same text goes into the high-priority notification.
   */
  public static String backgroundFailureSpeech(
      int contactCount, boolean smsPermission, boolean canSendSms) {
    String why;
    if (contactCount <= 0) why = "kayıtlı acil kişi yok";
    else if (!canSendSms) why = "telefon SMS gönderemiyor veya SIM kart hazır değil";
    else if (!smsPermission) why = "SMS izni verilmemiş";
    else why = "SMS gönderilemedi";
    return "Acil mesaj otomatik gönderilemedi, çünkü " + why + "." + BACKGROUND_SHARE_HINT;
  }

  /** Background variant of the rate-limit message: the share sheet cannot open off screen. */
  public static String backgroundRateLimitedSpeech() {
    return "Son bir saatte çok sayıda acil mesaj gönderildi; yeni mesaj otomatik gönderilmedi."
        + BACKGROUND_SHARE_HINT;
  }

  private static final String BACKGROUND_SHARE_HINT =
      " Mesajı göndermek için telefonun kilidini aç ve Rehber bildirimine dokun. Hemen yardım"
          + " için 112'yi ara.";

  /**
   * Duplicate/rate gate. Times are {@code SystemClock.elapsedRealtime()} values; the state is
   * persisted ({@link #serialize}/{@link #restore}) so recreating the activity does not reset
   * it. A send is recorded provisionally at dispatch ({@link #begin}) so a repeated trigger
   * cannot double-send while SMS is in flight, and kept only when something actually went out
   * ({@link #settle}); a failed attempt never blocks a retry.
   */
  public static final class Gate {
    private static final long HOUR_MS = 3_600_000L;
    private final ArrayDeque<long[]> sends = new ArrayDeque<>(); // {timeMs, severity}

    public Decision check(Reason reason, long nowMs) {
      prune(nowMs);
      long[] last = sends.peekLast();
      if (last != null && nowMs - last[0] < DEDUPE_WINDOW_MS && reason.severity <= last[1]) {
        return Decision.DUPLICATE;
      }
      if (sends.size() >= MAX_SENDS_PER_HOUR) return Decision.RATE_LIMITED;
      return Decision.ALLOW;
    }

    public void recordSent(Reason reason, long nowMs) {
      prune(nowMs);
      sends.addLast(new long[] {nowMs, reason.severity});
    }

    /** Provisional record when a send starts; returns the token for {@link #settle}. */
    public long begin(Reason reason, long nowMs) {
      recordSent(reason, nowMs);
      return nowMs;
    }

    /**
     * Keeps the record of {@link #begin} only when {@code delivered} (at least one SMS part
     * succeeded); otherwise drops it so a retry within the dedupe minute is not refused.
     */
    public void settle(long token, boolean delivered) {
      if (delivered) return;
      Iterator<long[]> it = sends.descendingIterator();
      while (it.hasNext()) {
        if (it.next()[0] == token) {
          it.remove();
          return;
        }
      }
    }

    /** Sends still counted at {@code nowMs} (the last hour). */
    public int count(long nowMs) {
      prune(nowMs);
      return sends.size();
    }

    /** Entries older than an hour, or "in the future" (another boot), no longer count. */
    private void prune(long nowMs) {
      Iterator<long[]> it = sends.iterator();
      while (it.hasNext()) {
        long t = it.next()[0];
        if (nowMs - t >= HOUR_MS || t > nowMs) it.remove();
      }
    }

    /**
     * "bootId;time,severity;…". {@code bootId} identifies the boot the elapsed-realtime values
     * belong to (Settings.Global.BOOT_COUNT; -1 when unknown).
     */
    public String serialize(long bootId) {
      StringBuilder sb = new StringBuilder().append(bootId);
      for (long[] e : sends) sb.append(';').append(e[0]).append(',').append(e[1]);
      return sb.toString();
    }

    /**
     * Rebuilds a gate saved by {@link #serialize}. Entries from another boot (elapsed-realtime
     * restarted), from the future or older than an hour are dropped; corrupt text gives an
     * empty gate.
     */
    public static Gate restore(String stored, long bootId, long nowMs) {
      Gate g = new Gate();
      if (stored == null || stored.isEmpty()) return g;
      String[] parts = stored.split(";");
      long savedBoot;
      try {
        savedBoot = Long.parseLong(parts[0].trim());
      } catch (NumberFormatException e) {
        return g;
      }
      if (savedBoot >= 0 && bootId >= 0 && savedBoot != bootId) return g;
      ArrayList<long[]> entries = new ArrayList<>();
      for (int i = 1; i < parts.length; i++) {
        String[] f = parts[i].split(",");
        if (f.length != 2) return new Gate();
        try {
          entries.add(new long[] {Long.parseLong(f[0].trim()), Long.parseLong(f[1].trim())});
        } catch (NumberFormatException e) {
          return new Gate();
        }
      }
      entries.sort((a, b) -> Long.compare(a[0], b[0]));
      for (long[] e : entries) g.sends.addLast(e);
      g.prune(nowMs);
      return g;
    }

    public static String speech(Decision d) {
      switch (d) {
        case DUPLICATE:
          return "Acil mesaj az önce gönderildi. Yeniden göndermek için bir dakika bekle; 112'yi"
              + " aramak için 112'yi ara de.";
        case RATE_LIMITED:
          return "Son bir saatte çok sayıda acil mesaj gönderildi; paylaşım ekranı açılıyor. 112"
              + " için 112'yi ara de.";
        default:
          return "";
      }
    }
  }

  // ---- Countdown session -------------------------------------------------------------------

  public static final class Session {
    /** "İptal …" delays a message by this much in total, however long somebody goes on talking. */
    public static final long HOLD_MS = 5_000L;

    private Reason reason;
    private long deadlineMs;
    /** No {@link #hold} reaches beyond this; set by the first one. */
    private long heldUntilMs = Long.MAX_VALUE;
    private boolean cancelled;
    private boolean dispatched;

    public Session(Reason reason, long nowMs, int seconds) {
      this.reason = reason;
      this.deadlineMs = nowMs + Math.max(0, seconds) * 1000L;
    }

    public Reason reason() {
      return reason;
    }

    public boolean isActive() {
      return !cancelled && !dispatched;
    }

    public int secondsLeft(long nowMs) {
      long left = deadlineMs - nowMs;
      return left <= 0 ? 0 : (int) ((left + 999) / 1000);
    }

    public boolean due(long nowMs) {
      return isActive() && nowMs >= deadlineMs;
    }

    /** A fall arriving during a manual countdown upgrades the reason and never extends it. */
    public boolean upgrade(Reason r, long nowMs, int seconds) {
      if (!isActive() || r.severity <= reason.severity) return false;
      reason = r;
      deadlineMs = Math.min(deadlineMs, nowMs + Math.max(0, seconds) * 1000L);
      return true;
    }

    public void sendNow(long nowMs) {
      if (isActive()) deadlineMs = Math.min(deadlineMs, nowMs);
    }

    /**
     * "İptal …" is being said: nothing goes out for this long, so that the sentence can end, but
     * once per countdown and by {@link #HOLD_MS} at most. Returns the time left to the message.
     */
    public long hold(long nowMs, long ms) {
      if (!isActive()) return Long.MAX_VALUE;
      if (heldUntilMs == Long.MAX_VALUE) heldUntilMs = deadlineMs + HOLD_MS;
      deadlineMs = Math.max(deadlineMs, Math.min(nowMs + ms, heldUntilMs));
      return Math.max(0L, deadlineMs - nowMs);
    }

    public boolean cancel() {
      if (!isActive()) return false;
      cancelled = true;
      return true;
    }

    public void markDispatched() {
      dispatched = true;
    }
  }

  // ---- Delivery report ---------------------------------------------------------------------

  /** Collects per-part SMS "sent" results and turns them into one spoken summary. */
  public static final class Delivery {
    private final List<String> numbers;
    private final int[] pending;
    private final boolean[] failed;

    public Delivery(List<String> numbers, int partsPerMessage) {
      this.numbers = new ArrayList<>(numbers);
      this.pending = new int[numbers.size()];
      this.failed = new boolean[numbers.size()];
      for (int i = 0; i < pending.length; i++) pending[i] = Math.max(1, partsPerMessage);
    }

    public void onPart(int contact, boolean ok) {
      if (contact < 0 || contact >= pending.length || pending[contact] == 0) return;
      pending[contact]--;
      if (!ok) failed[contact] = true;
    }

    /** The send call itself threw: no part results will arrive. */
    public void markFailed(int contact) {
      if (contact < 0 || contact >= pending.length) return;
      pending[contact] = 0;
      failed[contact] = true;
    }

    public boolean isComplete() {
      for (int p : pending) if (p > 0) return false;
      return true;
    }

    public int sentCount() {
      int n = 0;
      for (int i = 0; i < pending.length; i++) if (pending[i] == 0 && !failed[i]) n++;
      return n;
    }

    public int failedCount() {
      int n = 0;
      for (boolean f : failed) if (f) n++;
      return n;
    }

    public int unknownCount() {
      int n = 0;
      for (int i = 0; i < pending.length; i++) if (pending[i] > 0 && !failed[i]) n++;
      return n;
    }

    public boolean noneSent() {
      return sentCount() == 0;
    }

    public List<String> failedNumbers() {
      ArrayList<String> out = new ArrayList<>();
      for (int i = 0; i < failed.length; i++) if (failed[i]) out.add(numbers.get(i));
      return out;
    }

    /** Spoken escalation result; {@code timedOut} when the network never reported back. */
    public String summary(boolean timedOut) {
      int sent = sentCount(), bad = failedCount(), unknown = unknownCount();
      if (sent == 0 && unknown == 0) {
        return "Acil SMS gönderilemedi. Paylaşım ekranı açılıyor; 112'yi aramak için 112'yi ara de.";
      }
      StringBuilder sb = new StringBuilder();
      if (sent > 0) sb.append("Acil SMS ").append(sent).append(" kişiye gönderildi.");
      if (bad > 0) {
        if (sb.length() > 0) sb.append(' ');
        sb.append(bad).append(" kişiye gönderilemedi.");
      }
      if (unknown > 0) {
        if (sb.length() > 0) sb.append(' ');
        sb.append(unknown)
            .append(
                timedOut
                    ? " kişi için şebekeden sonuç gelmedi."
                    : " kişiye gönderim sürüyor.");
      }
      sb.append(" 112'yi aramak için 112'yi ara de.");
      return sb.toString();
    }
  }

  private EmergencyPlan() {}
}
