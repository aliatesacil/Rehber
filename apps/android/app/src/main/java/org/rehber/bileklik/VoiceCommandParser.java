package org.rehber.bileklik;

import java.util.Locale;

/**
 * Pure-Java Turkish hands-free voice command parser for blind users.
 * Supports both full utterance parsing ({@link #parse}) and ultra-fast early partial-result
 * dispatch ({@link #parsePartial}) so unmistakable commands fire in ~250-400 ms without waiting
 * for trailing silence.
 */
public final class VoiceCommandParser {
  private static final Locale TR = Locale.forLanguageTag("tr-TR");

  public enum Command {
    UNKNOWN,
    INSTANT_READ,
    DETECT_COLOR,
    CHECK_LIGHT,
    TOGGLE_FLASH,
    REPEAT,
    REPEAT_SLOW,
    SUMMARY_LAST,
    STOP,
    LOCATION,
    NEXT_STEP,
    REMAINING,
    TOGGLE_SOUND_MONITOR,
    // Instant on-device answers & daily-life tools: zero network, zero wasted wait.
    TIME,
    DATE,
    BATTERY,
    HELP,
    SHARE_LOCATION,
    FIND_BRACELET,
    FIND_LIGHT,
    SILENT_CLOCK,
    TOGGLE_QUIET_MODE,
    WEAR_GUIDE,
    SOS_CAREGIVER,
    // Targeted visual Q&A intents (instant from last read or question-routed live scan).
    ASK_EXPIRY,
    ASK_PRICE,
    ASK_DOSAGE,
    ASK_ALLERGEN,
    // Offline Turkish lira banknote recognition (colour + OCR + size fusion).
    IDENTIFY_MONEY,
    // On-device QR reading; links are never opened automatically.
    READ_QR,
    // Emergency contacts (SMS SOS) and a prefilled, never auto-placed 112 dial.
    EMERGENCY_CONTACTS,
    ADD_EMERGENCY_CONTACT,
    DIAL_EMERGENCY,
  }

  public static Command parse(String spoken) {
    String s = normalize(spoken);
    if (s.isEmpty()) return Command.UNKNOWN;

    // Safety stop commands always have highest priority.
    if (containsWord(s, "durdur")
        || containsWord(s, "dur")
        || containsWord(s, "sus")
        || containsWord(s, "iptal")
        || containsWord(s, "kapat")) {
      return Command.STOP;
    }
    if (s.contains("acil yardım")
        || s.contains("acil yardim")
        || s.contains("imdat")
        || s.contains("yakınıma haber")
        || s.contains("yakinima haber")
        || containsWord(s, "sos")) {
      return Command.SOS_CAREGIVER;
    }
    if (isEmergencyContactPhrase(s)) {
      return s.contains("ekle") || s.contains("kaydet")
          ? Command.ADD_EMERGENCY_CONTACT
          : Command.EMERGENCY_CONTACTS;
    }
    if (containsWord(s, "112") || s.contains("112 yi") || s.contains("ambulans"))
      return Command.DIAL_EMERGENCY;
    if (containsWord(s, "yardım")
        || containsWord(s, "yardim")
        || s.contains("ne yapabilirsin")
        || s.contains("neler yapabilirsin")
        || containsWord(s, "komutlar")) {
      return Command.HELP;
    }
    if (s.contains("bilekli") && (s.contains("nerede") || containsWord(s, "bul")))
      return Command.FIND_BRACELET;
    if (s.contains("takma rehberi")
        || s.contains("nasıl takılır")
        || s.contains("nasil takilir")
        || s.contains("konfor kontrol")) {
      return Command.WEAR_GUIDE;
    }
    if (s.contains("sessiz saat") || s.contains("titreşimle saat") || s.contains("titresimle saat"))
      return Command.SILENT_CLOCK;
    if (s.contains("sessiz mod")
        || s.contains("okul modu")
        || s.contains("toplantı modu")
        || s.contains("toplanti modu")) {
      return Command.TOGGLE_QUIET_MODE;
    }
    if (isQrWord(s)) return Command.READ_QR;
    if (s.contains("flaş") || s.contains("flas") || s.contains("fener")) return Command.TOGGLE_FLASH;
    if (s.contains("renk") || s.contains("rengi")) return Command.DETECT_COLOR;
    if (isLightWord(s) && (containsWord(s, "bul") || s.contains("nerede") || s.contains("kaynağ")))
      return Command.FIND_LIGHT;
    if (isLightWord(s) || s.contains("karanlık") || s.contains("aydınlık"))
      return Command.CHECK_LIGHT;

    // Targeted daily-life visual Q&A questions (checked before generic date/read/remaining).
    if (s.contains("son kullanma")
        || containsWord(s, "skt")
        || containsWord(s, "tett")
        || s.contains("tarihi geçmiş")
        || s.contains("tarihi gecmis")) {
      return Command.ASK_EXPIRY;
    }
    if (s.contains("dozaj")
        || containsWord(s, "dozu")
        || s.contains("miligram")
        || s.contains("nasıl kullanılır")
        || s.contains("nasil kullanilir")) {
      return Command.ASK_DOSAGE;
    }
    if (s.contains("alerjen")
        || s.contains("gluten")
        || s.contains("laktoz")
        || s.contains("fıstık var")
        || s.contains("fistik var")
        || s.contains("içindekiler")) {
      return Command.ASK_ALLERGEN;
    }
    if (isMoneyQuestion(s)) return Command.IDENTIFY_MONEY;
    if (s.contains("fiyat")
        || s.contains("kaç lira")
        || s.contains("kac lira")
        || s.contains("kaç tl")
        || s.contains("kac tl")
        || s.contains("tutar ne")
        || s.contains("banknot")) {
      return Command.ASK_PRICE;
    }
    if (s.contains("özet") || s.contains("ozet") || s.contains("kısaca") || s.contains("kisaca")) {
      return Command.SUMMARY_LAST;
    }
    if ((s.contains("yavaş") || s.contains("yavas"))
        && (s.contains("tekrar") || s.contains("oku") || s.contains("söyle"))) {
      return Command.REPEAT_SLOW;
    }
    if (s.contains("tekrar") || s.contains("bir daha") || s.contains("yeniden"))
      return Command.REPEAT;
    // "Pil ne kadar" must win over the route question "ne kadar (yol) kaldı".
    if (containsWord(s, "pil") || s.contains("pili") || s.contains("şarj") || s.contains("batarya"))
      return Command.BATTERY;
    if (s.contains("saat kaç") || containsWord(s, "saat") || s.contains("saati")) return Command.TIME;
    if (s.contains("günlerden") || s.contains("hangi gün") || s.contains("tarih")
        || s.contains("ayın kaçı") || s.contains("ne günü")) {
      return Command.DATE;
    }
    if (s.contains("konum") && s.contains("paylaş")) return Command.SHARE_LOCATION;
    if (s.contains("neredeyim") || s.contains("konum")) return Command.LOCATION;
    if (s.contains("sıradaki") || s.contains("siradaki") || s.contains("nereye"))
      return Command.NEXT_STEP;
    if (s.contains("kalan") || s.contains("ne kadar")) return Command.REMAINING;
    if (s.contains("çevre sesi")
        || s.contains("cevre sesi")
        || s.contains("ses tanıma")
        || s.contains("alarm dinle")) {
      return Command.TOGGLE_SOUND_MONITOR;
    }
    if (s.contains("oku") || s.contains("yazı") || s.contains("yazi") || s.contains("metin"))
      return Command.INSTANT_READ;
    return Command.UNKNOWN;
  }

  /**
   * Conservative early matcher for {@code SpeechRecognizer.onPartialResults}: fires immediately
   * when an unambiguous complete Turkish command token is recognized, cutting ~1.5 s of silence
   * tail latency while avoiding premature dispatch on incomplete prefixes like "bir" or "ışık".
   */
  public static Command parsePartial(String partial) {
    String s = normalize(partial);
    if (s.isEmpty()) return Command.UNKNOWN;
    if (containsWord(s, "durdur")
        || containsWord(s, "dur")
        || containsWord(s, "sus")
        || containsWord(s, "iptal")) {
      return Command.STOP;
    }
    if (s.contains("acil yardım") || s.contains("imdat")) return Command.SOS_CAREGIVER;
    if (containsWord(s, "yardım")) return Command.HELP;
    if (s.contains("sessiz saat")) return Command.SILENT_CLOCK;
    if (s.contains("sessiz mod") || s.contains("okul modu")) return Command.TOGGLE_QUIET_MODE;
    if (s.contains("takma rehberi")) return Command.WEAR_GUIDE;
    if (containsWord(s, "flaş") || containsWord(s, "flas") || containsWord(s, "fener"))
      return Command.TOGGLE_FLASH;
    if (containsWord(s, "renk") || containsWord(s, "rengi")) return Command.DETECT_COLOR;
    // "ışık" alone is held back: the user may still be saying "ışığı bul" or "ışık açık mı".
    if (containsWord(s, "karanlık")
        || containsWord(s, "aydınlık")
        || (isLightWord(s) && s.contains("açık mı"))) {
      return Command.CHECK_LIGHT;
    }
    if (isLightWord(s) && containsWord(s, "bul")) return Command.FIND_LIGHT;
    if (s.contains("son kullanma") || containsWord(s, "skt")) return Command.ASK_EXPIRY;
    if (containsWord(s, "dozaj")) return Command.ASK_DOSAGE;
    if (containsWord(s, "alerjen")) return Command.ASK_ALLERGEN;
    if (containsWord(s, "fiyatı")) return Command.ASK_PRICE;
    if (s.contains("kaç lira")
        || s.contains("kac lira")
        || containsWord(s, "banknot")
        || s.contains("parayı tanı")
        || s.contains("parayi tani")) {
      return Command.IDENTIFY_MONEY;
    }
    if (s.contains("karekod") || s.contains("kare kod")) return Command.READ_QR;
    if (containsWord(s, "özetle") || containsWord(s, "ozetle")) return Command.SUMMARY_LAST;
    if (s.contains("yavaş tekrar")) return Command.REPEAT_SLOW;
    if (containsWord(s, "tekrar") || containsWord(s, "yeniden")) return Command.REPEAT;
    if (containsWord(s, "pil")) return Command.BATTERY;
    if (s.contains("saat kaç")) return Command.TIME;
    if (containsWord(s, "günlerden") || containsWord(s, "tarih")) return Command.DATE;
    if (containsWord(s, "neredeyim")) return Command.LOCATION;
    if (containsWord(s, "sıradaki") || containsWord(s, "siradaki")) return Command.NEXT_STEP;
    if (containsWord(s, "kalan")) return Command.REMAINING;
    if (s.contains("çevre sesi")
        || s.contains("cevre sesi")
        || s.contains("ses tanıma")
        || s.contains("alarm dinle")) {
      return Command.TOGGLE_SOUND_MONITOR;
    }
    if (containsWord(s, "oku") || containsWord(s, "yazıyı") || containsWord(s, "metni"))
      return Command.INSTANT_READ;
    return Command.UNKNOWN;
  }

  /** "Bu kaç lira", "parayı tanı", "banknot", "para ne kadar" — but not a price-label question. */
  private static boolean isMoneyQuestion(String s) {
    if (s.contains("fiyat") || s.contains("tutar")) return false;
    return s.contains("kaç lira")
        || s.contains("kac lira")
        || s.contains("kaç liralık")
        || s.contains("kac liralik")
        || s.contains("banknot")
        || s.contains("parayı tanı")
        || s.contains("parayi tani")
        || s.contains("para tanı")
        || s.contains("para tani")
        || s.contains("para ne kadar")
        || s.contains("paranın değeri")
        || containsWord(s, "bu para");
  }

  private static boolean isQrWord(String s) {
    return s.contains("karekod")
        || s.contains("kare kod")
        || containsWord(s, "qr")
        || s.contains("qr kod");
  }

  private static boolean isEmergencyContactPhrase(String s) {
    return s.contains("acil kişi")
        || s.contains("acil kisi")
        || s.contains("acil numara")
        || s.contains("acil durum kişi")
        || s.contains("acil durum numara");
  }

  private static boolean isLightWord(String s) {
    return s.contains("ışık") || s.contains("ışığ") || s.contains("isik");
  }

  private static String normalize(String spoken) {
    if (spoken == null) return "";
    return spoken
        .toLowerCase(TR)
        .replaceAll("[^a-zçğıöşü0-9\\s]", " ")
        .replaceAll("\\s+", " ")
        .trim();
  }

  private static boolean containsWord(String text, String word) {
    return text.equals(word)
        || text.startsWith(word + " ")
        || text.endsWith(" " + word)
        || text.contains(" " + word + " ");
  }

  private VoiceCommandParser() {}
}
