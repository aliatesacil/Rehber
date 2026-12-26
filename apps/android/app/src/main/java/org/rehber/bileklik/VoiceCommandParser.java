package org.rehber.bileklik;

import java.util.Locale;
import java.util.regex.Pattern;

/**
 * Pure-Java Turkish hands-free voice command parser for blind users. {@link #parse} reads the whole
 * sentence; {@link #parsePartial} reads what the recogniser has so far, for {@link VoiceTurn}, which
 * lets only a stop word act before the sentence ends.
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
    /** Another row that is on or off; SwitchWish says which one and what is wanted of it. */
    SWITCH_ROW,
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
    // Danger was reported or a call is in doubt: "Acil yardım mı istiyorsun?" first.
    CONFIRM_SOS,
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
    /** What a call would do, told without sending anything. */
    EMERGENCY_DRILL,
    /** The page "Acil yardım": opened, nothing starts. */
    EMERGENCY_PAGE,
    // First setup of the bracelet (Wi-Fi, server, contacts); afterwards it runs without a phone.
    SETUP_BRACELET,
    // Banknote counting: "paraları say" starts it, "sıfırla" sets the total back to zero.
    COUNT_MONEY,
    RESET_COUNT,
    // "Asistan ve hesaplar": the server assistant's memory, instructions and accounts (optional).
    ASSISTANT_SETTINGS,
    // "Asistana sor": talk to the server assistant from the phone (memory, mail, calendar …).
    ASK_ASSISTANT,
    // Moving through the app, and through the text read last, without touching the screen.
    GO_BACK,
    GO_HOME,
    OPEN_SETTINGS,
    DESCRIBE_PAGE,
    TOUR,
    NEXT_SENTENCE,
    PREVIOUS_SENTENCE,
    SPELL,
    FASTER,
    SLOWER,
    SCREEN_VOICE,
    // The user's own name for the thing whose code was read last (LabelBook).
    NAME_THING,
    MY_THINGS,
  }

  public static Command parse(String spoken) {
    Command known = known(spoken);
    // A danger never ends in "anlayamadım": "karnıma sancı girdi" is asked about.
    return known == Command.UNKNOWN && EmergencyWords.inDistress(spoken) ? Command.CONFIRM_SOS : known;
  }

  /** The command by its own words, without the last look for a danger. */
  static Command known(String spoken) {
    String s = normalize(spoken);
    if (s.isEmpty()) return Command.UNKNOWN;

    // An emergency before everything else, stop words too: "dur düştüm" is a call for help and
    // "acil yardım istemiyorum" is none.
    EmergencyWords.Kind emergency = EmergencyWords.of(spoken);
    if (emergency == EmergencyWords.Kind.REFUSE) return Command.STOP;
    Command named = namedAfterACall(spoken);
    if (named != null) return named;
    if (emergency != EmergencyWords.Kind.NONE && !EmergencyWords.ordersStop(spoken)) {
      if (emergency == EmergencyWords.Kind.SOS) return Command.SOS_CAREGIVER;
      // "Bayıldı, ambulans çağır" says what to do: 112 is dialled, the caller starts the call.
      return emergency == EmergencyWords.Kind.ASK && EmergencyWords.asksFor112(spoken)
          ? Command.DIAL_EMERGENCY
          : Command.CONFIRM_SOS;
    }
    if ((saysStop(spoken) && !SwitchWish.stopsOnlyASwitch(spoken))
        || (containsWord(s, "kapat")
            && !EmergencyWords.asksToStay(spoken)
            && SwitchWish.in(spoken) == null)) {
      return Command.STOP;
    }
    if (isResetPhrase(s)) return Command.RESET_COUNT;
    if (isCountMoneyPhrase(s)) return Command.COUNT_MONEY;
    if (isEmergencyContactPhrase(s)) {
      return s.contains("ekle") || s.contains("kaydet")
          ? Command.ADD_EMERGENCY_CONTACT
          : Command.EMERGENCY_CONTACTS;
    }
    if (containsWord(s, "112")
        || s.contains("112 yi")
        || s.contains("ambulans")
        || EmergencyWords.asksFor112(spoken)) {
      return Command.DIAL_EMERGENCY;
    }
    if (EmergencyWords.helpWithATask(spoken)) return parseWish(s); // "ödevime yardım et"
    if (EmergencyWords.mayBeACall(spoken)) {
      // May come from someone who fell, whatever stands beside it (the wristband asks too).
      return Command.CONFIRM_SOS;
    }
    // "Yardım eder misin, yazıyı oku" asks politely for the reading, not for the help menu.
    String asked = s.replaceFirst("yard[ıi]m ed\\p{L}* m[ıi]s[ıi]n(?:[ıi]z)?", " ").trim();
    if (!asked.equals(s) && parseWish(asked) != Command.UNKNOWN) return parseWish(asked);
    if (containsWord(s, "yardım")
        || containsWord(s, "yardim")
        || s.contains("ne yapabilirsin")
        || s.contains("neler yapabilirsin")
        || containsWord(s, "komutlar")) {
      return Command.HELP;
    }
    return parseWish(s);
  }

  // On EmergencyWords.fold(): small letters without Turkish signs.
  private static final String CALL_NAME = "acil (?:yardim|durum|cagri)";
  private static final String PLEASE = "(?:(?:bana|lutfen|rehber|simdi) )*";
  private static final Pattern DRILL =
      named("(?:(?:" + CALL_NAME + "|imdat|sos) )?tatbikat(?:i|ini|imizi)?", "yap|baslat|dene", true);
  private static final Pattern CONTACTS =
      named(
          CALL_NAME + " kisi(?:si|sini|yi|ler|leri|lerini|lerim|lerimi|lerimiz|lerimizi)",
          "goster|ac|oku|soyle|dinle|listele|duzenle|degistir|sil", false);
  private static final Pattern ADD_CONTACT =
      named(CALL_NAME + " kisi(?:si|sini|yi|ler|leri|lerini|lerime|lerine)?", "ekle|kaydet", false);
  private static final Pattern PAGE =
      named(CALL_NAME + " (?:(?:menu|sayfa|ekran|bolum)\\w{0,7}|ayar(?:i|lari|larini))", "ac|goster|git|gir|gec|oku|soyle", true);
  private static final Pattern WRITING =
      named(
          "(?:" + CALL_NAME + "|imdat|sos)(?: (?:cekic|fren|kol|buton|dugme|cikis|kapi|canta|dolab|kutu)\\w*){0,2}"
              + " (?:yazi(?:si|lari)|levhasi|tabelasi|etiketi|mesaj(?:i|lari)|brosuru|kitapcigi|talimat(?:i|lari)|afisi)n[iu]",
          "oku", false);

  /** The whole sentence is this name and what to do with it; {@code alone}: or the name alone. */
  private static Pattern named(String name, String verbs, boolean alone) {
    String verb = " (?:" + verbs + ")(?:(?:[ae]bil)?[aeiu]?r m[iu]s[iu]n(?:[iu]z)?|y?[iu]n(?:[iu]z)?|sana|sene|[ae]l[iu]m)?";
    return Pattern.compile(PLEASE + name + "(?:" + verb + ")" + (alone ? "?" : "") + "(?: lutfen)?");
  }

  /**
   * "Acil yardım tatbikatı yap", "acil yardım kişilerini göster", "imdat freni yazısını oku": the words of a call are
   * only part of a name. The drill, the contacts and the page are commands; any other thing is asked about, which is
   * the wristband's rule for a call word in the name of a thing (TELEFONSUZ_AJAN.md). Null for every other sentence:
   * one word more ("acil yardım kişilerime haber ver", "… ama düştüm") and it is the call it was.
   */
  static Command namedAfterACall(String spoken) {
    String s = EmergencyWords.fold(spoken);
    if (DRILL.matcher(s).matches()) return Command.EMERGENCY_DRILL;
    if (CONTACTS.matcher(s).matches()) return Command.EMERGENCY_CONTACTS;
    if (ADD_CONTACT.matcher(s).matches()) return Command.ADD_EMERGENCY_CONTACT;
    if (PAGE.matcher(s).matches()) return Command.EMERGENCY_PAGE;
    return WRITING.matcher(s).matches() ? Command.CONFIRM_SOS : null;
  }

  /** "Dur", "sus", "iptal": words that stop, whatever else the sentence says. */
  static boolean saysStop(String spoken) {
    String s = normalize(spoken);
    return !EmergencyWords.asksToStay(spoken)
        && (containsWord(s, "durdur")
            || containsWord(s, "dur")
            || containsWord(s, "sus")
            || (containsWord(s, "iptal") && !s.contains("iptal etme") && !s.contains("iptal olma")));
  }

  /** The commands that are neither an emergency nor the help menu. */
  private static Command parseWish(String s) {
    Command screen = parseScreen(s);
    if (screen != Command.UNKNOWN) return screen;
    if (isAssistantSettingsPhrase(s)) return Command.ASSISTANT_SETTINGS;
    if (isAskAssistantPhrase(s)) return Command.ASK_ASSISTANT;
    if (isSetupPhrase(s)) return Command.SETUP_BRACELET;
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
    SwitchWish wish = SwitchWish.in(s);
    if (wish != null) return wish.command();
    if (isQrWord(s)) return Command.READ_QR;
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
    if (SmartTextAnalyzer.asksHowMuchToTake(s)) return Command.ASK_DOSAGE; // "ne kadar içeyim" is no distance
    if (s.contains("kalan") || s.contains("ne kadar")) return Command.REMAINING;
    // Not "yanık kokusu geliyor".
    if (s.startsWith("oku") || s.contains(" oku") || s.contains("yazı") || s.contains("yazi") || s.contains("metin"))
      return Command.INSTANT_READ;
    return Command.UNKNOWN;
  }

  /** Pages, sentences and names of things: whole phrases, so everyday sentences do not hit them. */
  private static Command parseScreen(String s) {
    if (s.matches("(bir )?geri( d[öo]n| git| gel)?")) return Command.GO_BACK;
    if (s.matches("(ana sayfa|ana ekran|ba[şs]a d[öo]n).*") && !s.contains("oku")) return Command.GO_HOME;
    if (s.matches("ayarlar[ıi]?( a[çc]| g[öo]ster)?|ayarlara (gir|git)")) return Command.OPEN_SETTINGS;
    if (s.matches("(bu |bulundu[ğg]um )?(sayfada|ekranda) ne(ler)? var|hangi (sayfaday[ıi]m|ekranday[ıi]m)"))
      return Command.DESCRIBE_PAGE;
    if (s.matches("(bana )?uygulamay[ıi] (bana )?(tan[ıi]t|anlat)")) return Command.TOUR;
    if (s.matches("(bir )?sonraki c[üu]mle.*|devam( et)?|okumaya devam( et)?")) return Command.NEXT_SENTENCE;
    if (s.matches("(bir )?[öo]nceki c[üu]mle.*")) return Command.PREVIOUS_SENTENCE;
    if (s.contains("harf harf") || s.matches("hecele|kodla|heceleyerek (oku|s[öo]yle)")) return Command.SPELL;
    if (s.matches("(biraz |daha )*h[ıi]zl[ıi] konu[şs]")) return Command.FASTER;
    if (s.matches("(biraz |daha )*yava[şs] konu[şs]")) return Command.SLOWER;
    if (s.matches("(ad verdi[ğg]im )?e[şs]yalar([ıi]m)?([ıi])?( a[çc]| oku| s[öo]yle)?")) return Command.MY_THINGS;
    return LabelBook.nameIn(s) != null ? Command.NAME_THING : Command.UNKNOWN;
  }

  /**
   * Conservative matcher for {@code SpeechRecognizer.onPartialResults}: a command only when it is
   * complete, not for prefixes like "bir" or "ışık". A stop word acts at once; any other command is
   * what is left when the recogniser breaks off before its result ({@link VoiceTurn}).
   * Words of an emergency wait for the whole sentence: "acil yardım" may go on with "istemiyorum",
   * "acil yardım istiyorum, iptal" with "etme".
   */
  public static Command parsePartial(String partial) {
    String s = normalize(partial);
    if (s.isEmpty()) return Command.UNKNOWN;
    if (s.contains("yardım")
        || s.contains("acil")
        || EmergencyWords.of(partial) != EmergencyWords.Kind.NONE) {
      return Command.UNKNOWN;
    }
    if (containsWord(s, "durdur")
        || containsWord(s, "dur")
        || containsWord(s, "sus")
        || containsWord(s, "iptal")) {
      return Command.STOP;
    }
    // "Sonraki cümleyi oku", "bunun adı renkli kalem": the words that follow are not commands.
    if (s.contains("cümle") || s.contains("cumle") || s.contains("harf")) return parseScreen(s);
    if (s.matches("(bunun ad[ıi]|buna |bunu ).*") && !s.equals("bunu oku")) return Command.UNKNOWN;
    // Rows of the app with "oku" in their name (AppMap): the camera must not open halfway through.
    if (s.matches(".*(galeri|foto[ğg]raf|telefonsuz|okuduklar).*")) return Command.UNKNOWN;
    if (isResetPhrase(s)) return Command.RESET_COUNT;
    if (s.contains("sessiz saat")) return Command.SILENT_CLOCK;
    if (s.contains("sessiz mod") || s.contains("okul modu")) return Command.TOGGLE_QUIET_MODE;
    if (s.contains("takma rehberi")) return Command.WEAR_GUIDE;
    if (s.contains("bileklik kurulum")) return Command.SETUP_BRACELET;
    if (s.contains("asistan ayar")
        || containsWord(s, "hesaplarım")
        || containsWord(s, "hesaplarim")) {
      return Command.ASSISTANT_SETTINGS;
    }
    if (s.contains("asistana sor") || s.contains("asistanla konuş") || s.contains("asistanla konus"))
      return Command.ASK_ASSISTANT;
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
    // Not "çocuk pil …", which may go on with "yuttu".
    if (s.equals("pil") || s.startsWith("pil ")) return Command.BATTERY;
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

  /** "Sıfırla", "sayımı sıfırla", "toplamı sıfırla". */
  private static boolean isResetPhrase(String s) {
    return containsWord(s, "sıfırla") || containsWord(s, "sifirla");
  }

  /** "Paraları say", "para say", "parayı say", "para sayımı", "paraları topla". */
  private static boolean isCountMoneyPhrase(String s) {
    boolean money = s.contains("para") || s.contains("banknotları") || s.contains("banknotlari");
    return money
        && (containsWord(s, "say")
            || s.contains("sayımı")
            || s.contains("sayimi")
            || containsWord(s, "topla"));
  }

  /**
   * "Asistan ayarları", "asistanı yönet", "hesaplarım", "bağlı hesaplar", "hesap bağla", "hafızamı
   * yönet", "talimatlarımı yönet". Checked before the bracelet setup phrases ("asistan kurulumu" is
   * the assistant, "bileklik kurulumu" stays the bracelet).
   */
  private static boolean isAssistantSettingsPhrase(String s) {
    boolean assistant = s.contains("asistan");
    boolean manage = s.contains("ayar") || s.contains("yönet") || s.contains("yonet") || s.contains("kurulum");
    if (assistant && manage) return true;
    if (s.contains("hesaplarım") || s.contains("hesaplarim") || s.contains("bağlı hesap")
        || s.contains("bagli hesap")) {
      return true;
    }
    if ((s.contains("hesab") || s.contains("hesap")) && (s.contains("bağla") || s.contains("bagla")))
      return true;
    return (s.contains("hafızam") || s.contains("hafizam") || s.contains("talimatlarım")
            || s.contains("talimatlarim"))
        && (s.contains("yönet") || s.contains("yonet"));
  }

  /** "Asistana sor", "asistanla konuş", "asistanı aç"; settings win first, "asistan" alone is unknown. */
  private static boolean isAskAssistantPhrase(String s) {
    return s.contains("asistana")
        || s.contains("asistanla")
        || s.contains("asistanı aç")
        || s.contains("asistani ac");
  }

  /** "Bileklik kurulumu", "kurulum", "bilekliği kur", "bileklik ayarları". */
  private static boolean isSetupPhrase(String s) {
    return s.contains("kurulum")
        || (s.contains("bilekli")
            && (containsWord(s, "kur") || s.contains("ayarla") || s.contains("ayarı")));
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

  static String normalize(String spoken) {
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
