package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.List;

/**
 * The main screen as someone hears it: a home page with eight rows and seven short pages behind them.
 * Written down as data so the rules that make it usable without sight are tested (AppMapTest): few
 * choices in one group, short plain names that differ from the first sound, the most used action
 * first, the call for help last on the home page (right above the two fixed buttons) and first on
 * its own page, and never more than two steps from home. MainActivity draws it and runs the items.
 */
final class AppMap {
  private AppMap() {}

  enum Page {
    HOME("Ana sayfa", null),
    READ("Okuduklarım", HOME),
    IDENTIFY("Tanı", HOME),
    ROUTE("Yol", HOME),
    ROUTE_PREPARE("Yeni rota hazırla", ROUTE),
    BRACELET("Bileklik", HOME),
    SETTINGS("Ayarlar", HOME),
    EMERGENCY("Acil yardım", HOME);

    final String title;
    final Page parent;

    Page(String title, Page parent) {
      this.title = title;
      this.parent = parent;
    }
  }

  enum Kind {
    /** Opens a page or runs once. */
    ACTION,
    /** On or off, spoken as a switch. */
    SWITCH,
    /** Shows its current value; a tap offers the values in a list. */
    VALUE
  }

  enum Item {
    // --- home
    READ_NOW(Page.HOME, "", "Yazı oku", "Kamera açılır, yazıyı görünce okur", R.drawable.ic_camera),
    OPEN_IDENTIFY(Page.HOME, "", "Tanı", "Para, renk, barkod, ışık, sesler", R.drawable.ic_image, Page.IDENTIFY),
    ASK_ASSISTANT(Page.HOME, "", "Asistana sor", "Hava, takvim, e-posta, hatırlatma", R.drawable.ic_mic),
    OPEN_READ(Page.HOME, "", "Okuduklarım", "Yeniden dinle, cümle cümle dinle", R.drawable.ic_volume, Page.READ),
    OPEN_ROUTE(Page.HOME, "", "Yol", "Neredeyim, rota takibi", R.drawable.ic_navigation, Page.ROUTE),
    OPEN_BRACELET(Page.HOME, "", "Bileklik", "Bağlan, bul, saat ve pil", R.drawable.ic_watch, Page.BRACELET),
    OPEN_SETTINGS(Page.HOME, "", "Ayarlar", "Konuşma hızı, sessiz mod, profil", R.drawable.ic_info, Page.SETTINGS),
    OPEN_EMERGENCY(Page.HOME, "", "Acil yardım", "Yakınlarına haber ver, 112'yi ara", R.drawable.ic_warning, Page.EMERGENCY),

    // --- reading
    REPLAY(Page.READ, "Son okunan yazı", "Baştan dinle", "", R.drawable.ic_replay),
    SENTENCE_NEXT(Page.READ, "Son okunan yazı", "Sonraki cümle", "", R.drawable.ic_right),
    SENTENCE_BACK(Page.READ, "Son okunan yazı", "Önceki cümle", "", R.drawable.ic_left),
    SPELL(Page.READ, "Son okunan yazı", "Harf harf söyle", "Şifre, ad ve kodlar için", R.drawable.ic_file),
    SHARE_TEXT(Page.READ, "Son okunan yazı", "Paylaş", "Yazıyı başka uygulamaya gönder", R.drawable.ic_share),
    /** Only while the last thing read was a code. */
    NAME_THING(Page.READ, "Son okunan yazı", "Eşyaya ad ver", "Bu kodu bir daha adıyla söyler", R.drawable.ic_save),
    PICK_PHOTO(Page.READ, "Başka yolla oku", "Galeriden oku", "Kayıtlı bir fotoğraf seç", R.drawable.ic_image),
    TAKE_PHOTO(Page.READ, "Başka yolla oku", "Fotoğraf çekip oku", "Telefonun kendi kamerasıyla", R.drawable.ic_camera),

    // --- what is this
    MONEY(Page.IDENTIFY, "Kamerayla tanı", "Para tanı", "Tek banknotun değeri", R.drawable.ic_camera),
    MONEY_COUNT(Page.IDENTIFY, "Kamerayla tanı", "Banknotları say", "Tek tek göster, toplamı duy", R.drawable.ic_camera),
    COLOR(Page.IDENTIFY, "Kamerayla tanı", "Renk tanı", "Giysi ya da eşyanın rengi", R.drawable.ic_image),
    CODE(Page.IDENTIFY, "Kamerayla tanı", "Eşya ya da barkod", "Ambalajı göster; ad da verebilirsin", R.drawable.ic_image),
    LIGHT(Page.IDENTIFY, "Kamerayla tanı", "Ortam ışığı", "Karanlık mı, aydınlık mı", R.drawable.ic_camera),
    LIGHT_FIND(Page.IDENTIFY, "Kamerayla tanı", "Işığı bul", "Lamba ya da pencerenin yönü, sesle", R.drawable.ic_image),
    MY_THINGS(Page.IDENTIFY, "Eşyalarım ve sesler", "Ad verdiğim eşyalar", "Dinle, adını değiştir, sil", R.drawable.ic_save),
    SOUND_MONITOR(Page.IDENTIFY, "Eşyalarım ve sesler", "Çevre seslerini dinle", "Alarm, siren, korna, kapı zili", R.drawable.ic_volume, Kind.SWITCH),

    // --- on the way
    WHERE_AM_I(Page.ROUTE, "Yürürken", "Neredeyim", "Sokak ve yakındaki nokta", R.drawable.ic_gps),
    ROUTE_START(Page.ROUTE, "Yürürken", "Rotayı başlat", "Yönü ses ve titreşimle bildirir", R.drawable.ic_navigation),
    ROUTE_NEXT(Page.ROUTE, "Yürürken", "Sıradaki adım", "", R.drawable.ic_right),
    ROUTE_LEFT(Page.ROUTE, "Yürürken", "Kalan yol", "", R.drawable.ic_gps),
    SHARE_LOCATION(Page.ROUTE, "Yürürken", "Yerimi paylaş", "Konumunu birine gönder", R.drawable.ic_share),
    ROUTES(Page.ROUTE, "Rotalar", "Kayıtlı rotalarım", "Seç, adını değiştir, sil", R.drawable.ic_folder),
    OPEN_ROUTE_PREPARE(Page.ROUTE, "Rotalar", "Yeni rota hazırla", "Gören bir refakatçiyle", R.drawable.ic_save, Page.ROUTE_PREPARE),

    // --- preparing a route, with a sighted companion
    RECORD(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Rota kaydı", "Yürürken noktaları ekle", R.drawable.ic_gps, Kind.SWITCH),
    POINT_LEFT(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Sola dönüş ekle", "", R.drawable.ic_left),
    POINT_RIGHT(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Sağa dönüş ekle", "", R.drawable.ic_right),
    POINT_STRAIGHT(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Düz devam ekle", "", R.drawable.ic_navigation),
    POINT_ARRIVED(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Varış ekle", "", R.drawable.ic_gps),
    POINT_UNDO(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Geri al", "Son noktayı siler", R.drawable.ic_delete),
    RECORD_USE(Page.ROUTE_PREPARE, "Yürüyerek kaydet", "Bu rotayı kullan", "Kaydettiğin rota etkin olur", R.drawable.ic_save),
    RECORD_SHARE(Page.ROUTE_PREPARE, "Dosya", "Kaydı paylaş", "Yeni rotayı dosya olarak gönder", R.drawable.ic_share),
    ROUTE_FILE(Page.ROUTE_PREPARE, "Dosya", "Rota dosyası seç", "Yürünerek denenmiş bir rota", R.drawable.ic_folder),
    ROUTE_SAVE(Page.ROUTE_PREPARE, "Dosya", "Etkin rotayı sakla", "Kayıtlı rotalarına ekler", R.drawable.ic_save),
    ROUTE_CABLE(Page.ROUTE_PREPARE, "Bilekliğe aktar", "Kabloyla aktar", "Telefonsuz yürümek için", R.drawable.ic_usb),
    ROUTE_CABLE_STOP(Page.ROUTE_PREPARE, "Bilekliğe aktar", "Aktarımı iptal et", "", R.drawable.ic_close),

    // --- bracelet
    CONNECT(Page.BRACELET, "Her gün", "Bağlan", "Son kullandığın bilekliğe", R.drawable.ic_bluetooth),
    FIND(Page.BRACELET, "Her gün", "Titret ve bul", "Bilekliğin yerini titreşimle bul", R.drawable.ic_vibration),
    STATUS(Page.BRACELET, "Her gün", "Saat ve pil", "Saati, günü ve pilleri söyler", R.drawable.ic_info),
    SILENT_CLOCK(Page.BRACELET, "Her gün", "Sessiz saat", "Saati titreşimle bildirir", R.drawable.ic_watch),
    CUES(Page.BRACELET, "Öğren", "Titreşimleri öğren", "Sol, sağ, düz ve varış işaretleri", R.drawable.ic_vibration),
    WEAR(Page.BRACELET, "Öğren", "Doğru takma", "Her dokunuşta bir adım anlatır", R.drawable.ic_watch),
    SCAN(Page.BRACELET, "Kurulum", "Yeni bileklik ara", "Yakındaki bileklikleri listeler", R.drawable.ic_bluetooth),
    SETUP(Page.BRACELET, "Kurulum", "Bileklik kurulumu", "Bir kez ayarla, telefonsuz çalışsın", R.drawable.ic_save),
    BACKGROUND(Page.BRACELET, "Kurulum", "Arka planda çalış", "Ekran kapansa da bağlı kalır", R.drawable.ic_watch, Kind.SWITCH),
    DIAGNOSTICS(Page.BRACELET, "Kurulum", "Sorun giderme", "Bağlantı ve pil ayrıntıları", R.drawable.ic_info),

    // --- settings
    SPEED(Page.SETTINGS, "Konuşma", "Konuşma hızı", "", R.drawable.ic_volume, Kind.VALUE),
    IMPORTANT_FIRST(Page.SETTINGS, "Konuşma", "Önemli bilgi önce", "Tarih, doz ve tutarı başta söyler", R.drawable.ic_info, Kind.SWITCH),
    QUIET(Page.SETTINGS, "Konuşma", "Sessiz mod", "Yalnız titreşim; acil sesler sürer", R.drawable.ic_vibration, Kind.SWITCH),
    SOUND_KINDS(Page.SETTINGS, "Konuşma", "Hangi sesler dinlensin", "Alarm, kapı, bebek, köpek ve diğerleri", R.drawable.ic_volume),
    SELF_VOICE(Page.SETTINGS, "Ekranı kullanma", "Dokunduğumu söyle", "Ekran okuyucu olmadan sesli kullanım", R.drawable.ic_replay, Kind.SWITCH),
    ROTATE(Page.SETTINGS, "Ekranı kullanma", "Ekran dönsün", "Telefon yan dönünce ekran da döner", R.drawable.ic_vibration, Kind.SWITCH),
    TOUR(Page.SETTINGS, "Ekranı kullanma", "Uygulamayı tanıt", "Kısa sesli tanıtım", R.drawable.ic_info),
    PROFILE(Page.SETTINGS, "Ekranı kullanma", "Kullanım profili", "", R.drawable.ic_info, Kind.VALUE),
    ACCOUNTS(Page.SETTINGS, "Kurulum", "Asistan ve hesaplar", "E-posta, takvim ve asistanın hafızası", R.drawable.ic_mic),
    PHONE_FREE(Page.SETTINGS, "Kurulum", "Telefonsuz yazı okuma", "Bilekliğin kendi interneti", R.drawable.ic_cellular),
    ARM(Page.SETTINGS, "Kurulum", "Kol hareketi kaydı", "Saatin kol komutları için deneme", R.drawable.ic_replay),

    // --- emergency
    SOS(Page.EMERGENCY, "", "Yakınlarıma haber ver", "Konumunla mesaj gönderir", R.drawable.ic_warning),
    CALL_112(Page.EMERGENCY, "", "112'yi ara", "Numara hazır gelir, aramayı sen başlatırsın", R.drawable.ic_warning),
    CONTACTS(Page.EMERGENCY, "", "Acil kişilerim", "En çok üç kişi: ekle, sil, dinle", R.drawable.ic_share),
    DRILL(Page.EMERGENCY, "", "Tatbikat yap", "Ne olacağını anlatır, mesaj gitmez", R.drawable.ic_info);

    final Page page;
    final String group;
    final String title;
    /** Shown under the title and spoken after it; empty when the title says it all. */
    final String hint;
    final int icon;
    final Kind kind;
    /** The page this row opens, or null when it does something itself. */
    final Page opens;

    Item(Page page, String group, String title, String hint, int icon) {
      this(page, group, title, hint, icon, Kind.ACTION, null);
    }

    Item(Page page, String group, String title, String hint, int icon, Kind kind) {
      this(page, group, title, hint, icon, kind, null);
    }

    Item(Page page, String group, String title, String hint, int icon, Page opens) {
      this(page, group, title, hint, icon, Kind.ACTION, opens);
    }

    Item(Page page, String group, String title, String hint, int icon, Kind kind, Page opens) {
      this.page = page;
      this.group = group;
      this.title = title;
      this.hint = hint;
      this.icon = icon;
      this.kind = kind;
      this.opens = opens;
    }
  }

  static final class Group {
    final String title;
    final List<Item> items = new ArrayList<>();

    Group(String title) {
      this.title = title;
    }
  }

  /** The rows of a page in reading order, under their headings ("" = no heading). */
  static List<Group> groups(Page page) {
    List<Group> out = new ArrayList<>();
    for (Item i : Item.values()) {
      if (i.page != page) continue;
      Group last = out.isEmpty() ? null : out.get(out.size() - 1);
      if (last == null || !last.title.equals(i.group)) out.add(last = new Group(i.group));
      last.items.add(i);
    }
    return out;
  }

  /** "Bu sayfada ne var": the page, its rows group by group, and the way back. */
  static String describe(Page page) {
    StringBuilder b = new StringBuilder(page.title);
    b.append(page == Page.HOME ? ". " : " sayfası. ");
    for (Group g : groups(page)) {
      if (!g.title.isEmpty()) b.append(g.title).append(": ");
      for (int i = 0; i < g.items.size(); i++) {
        if (i > 0) b.append(", ");
        b.append(g.items.get(i).title);
      }
      b.append(". ");
    }
    b.append("En altta solda Konuş, sağda Durdur var.");
    if (page != Page.HOME) b.append(" Geri düğmesi sol üstte.");
    return b.toString();
  }

  /**
   * The row someone names aloud, or null: "Sorun giderme", "yol sayfasını aç". Whatever stands on
   * the screen can be said to "Konuş", also from another page.
   */
  static Item spoken(String said) {
    // "sayfasını aç" and the like, but never the last word of a name ("Rota dosyası seç").
    String all = plain(said), s = all.replaceAll(" (sayfasi|sayfasini|satiri|satirini)?( ?(ac|sec|goster))?$", "").trim();
    for (Item i : Item.values()) if (all.equals(plain(i.title))) return i;
    if (s.isEmpty()) return null;
    for (Item i : Item.values()) {
      String t = plain(i.title);
      // "Konuşma hızını aç": the ending belongs to the sentence, not to the name.
      if (s.equals(t) || (!s.equals(all) && s.matches(java.util.regex.Pattern.quote(t) + "(n?[iu])"))) return i;
    }
    return null;
  }

  /** {@link #spoken}, unless the words are an emergency or "dur": those keep their meaning. */
  static Item chosen(String said) {
    switch (VoiceCommandParser.parse(said)) {
      case SOS_CAREGIVER:
      case CONFIRM_SOS:
      case DIAL_EMERGENCY:
      case STOP:
        return null;
      default:
        return spoken(said);
    }
  }

  private static String plain(String s) {
    String t = s == null ? "" : s.toLowerCase(new java.util.Locale("tr", "TR"));
    String from = "çğıöşüâî", to = "cgiosuai";
    StringBuilder b = new StringBuilder();
    for (char c : t.toCharArray()) {
      int k = from.indexOf(c);
      char d = k >= 0 ? to.charAt(k) : c;
      b.append((d >= 'a' && d <= 'z') || (d >= '0' && d <= '9') ? d : d == '\'' || d == '’' ? "" : " ");
    }
    return b.toString().replaceAll(" +", " ").trim();
  }
}
