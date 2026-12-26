package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

public class VoiceCommandParserTest {
  @Test
  public void mapsTurkishVoiceCommandsAccurately() {
    assertEquals(VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parse("Yazıyı oku"));
    assertEquals(VoiceCommandParser.Command.DETECT_COLOR, VoiceCommandParser.parse("Bu ne renk?"));
    assertEquals(VoiceCommandParser.Command.CHECK_LIGHT, VoiceCommandParser.parse("Işık açık mı"));
    assertEquals(VoiceCommandParser.Command.TOGGLE_FLASH, VoiceCommandParser.parse("Flaş aç"));
    assertEquals(VoiceCommandParser.Command.REPEAT, VoiceCommandParser.parse("Tekrar oku"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("Durdur!"));
    assertEquals(VoiceCommandParser.Command.LOCATION, VoiceCommandParser.parse("Ben neredeyim"));
    assertEquals(VoiceCommandParser.Command.NEXT_STEP, VoiceCommandParser.parse("Sıradaki adım"));
    assertEquals(VoiceCommandParser.Command.REMAINING, VoiceCommandParser.parse("Kalan yol ne kadar"));
    assertEquals(
        VoiceCommandParser.Command.TOGGLE_SOUND_MONITOR,
        VoiceCommandParser.parse("Çevre sesi tanıma"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse("hava güzel"));
  }

  /** The sentence is heard to its end now, so its "kapat" is about the thing it names. */
  @Test
  public void turningOneThingOffIsNotStoppingEverything() {
    for (String said : new String[] {"flaş kapat", "Flaşı kapat", "feneri kapat", "flaşı durdur"})
      assertEquals(said, VoiceCommandParser.Command.TOGGLE_FLASH, VoiceCommandParser.parse(said));
    for (String said : new String[] {"sessiz mod kapat", "Sessiz modu kapat", "okul modunu kapat", "sessiz mod iptal"})
      assertEquals(said, VoiceCommandParser.Command.TOGGLE_QUIET_MODE, VoiceCommandParser.parse(said));
    for (String said : new String[] {"çevre sesini kapat", "Çevre sesi tanımayı kapat", "alarm dinlemeyi kapat"})
      assertEquals(said, VoiceCommandParser.Command.TOGGLE_SOUND_MONITOR, VoiceCommandParser.parse(said));
    for (String said : new String[] {"kapat", "kamerayı kapat", "asistanı kapat", "dur", "iptal et", "sus sessiz mod"})
      assertEquals(said, VoiceCommandParser.Command.STOP, VoiceCommandParser.parse(said));
  }

  @Test
  public void politeHelpIsNotTheHelpMenu() {
    assertEquals(VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parse("yardım eder misin yazıyı oku"));
    // A "yardım" that may be a call is asked about first, as on the wristband.
    assertEquals(VoiceCommandParser.Command.CONFIRM_SOS, VoiceCommandParser.parse("Yardım edebilir misin, saat kaç?"));
    for (String said : new String[] {"bana yardım eder misin", "yardımcı olur musun"})
      assertNotEquals(said, VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parse(said));
  }

  @Test
  public void opensBraceletSetupByVoice() {
    for (String phrase :
        new String[] {
          "Bileklik kurulumu", "kurulum", "Bilekliği kur", "bileklik ayarları",
          "kurulum kipini aç", "Bilekliğimi ayarla"
        }) {
      assertEquals(phrase, VoiceCommandParser.Command.SETUP_BRACELET, VoiceCommandParser.parse(phrase));
    }
    assertEquals(
        VoiceCommandParser.Command.SETUP_BRACELET,
        VoiceCommandParser.parsePartial("bileklik kurulumu"));
    // Neighbouring commands keep their meaning.
    assertEquals(
        VoiceCommandParser.Command.FIND_BRACELET, VoiceCommandParser.parse("Bilekliğim nerede"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("Kurulumu iptal et"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("bileklik"));
  }

  @Test
  public void opensAssistantSettingsByVoice() {
    for (String phrase :
        new String[] {
          "Asistan ayarları", "asistan ayarlarını aç", "Asistanı yönet", "Hesaplarım",
          "bağlı hesaplar", "Google hesabımı bağla", "hesap bağla", "hafızamı yönet",
          "talimatlarımı yönet", "asistan kurulumu"
        }) {
      assertEquals(phrase, VoiceCommandParser.Command.ASSISTANT_SETTINGS, VoiceCommandParser.parse(phrase));
    }
    assertEquals(
        VoiceCommandParser.Command.ASSISTANT_SETTINGS, VoiceCommandParser.parsePartial("asistan ayarları"));
    assertEquals(VoiceCommandParser.Command.ASSISTANT_SETTINGS, VoiceCommandParser.parsePartial("hesaplarım"));
    // Neighbours keep their meaning.
    assertEquals(VoiceCommandParser.Command.SETUP_BRACELET, VoiceCommandParser.parse("bileklik ayarları"));
    assertEquals(VoiceCommandParser.Command.SETUP_BRACELET, VoiceCommandParser.parse("kurulum"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("asistan ayarlarını kapat"));
    // "Yardım" alone or to somebody may be a call: asked, as on the wristband.
    assertEquals(VoiceCommandParser.Command.CONFIRM_SOS, VoiceCommandParser.parse("asistan yardım"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse("asistan"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("asistan"));
  }

  @Test
  public void opensPhoneAssistantByVoice() {
    for (String phrase :
        new String[] {"Asistana sor", "asistana bir şey soracağım", "Asistanla konuş", "asistanı aç"}) {
      assertEquals(phrase, VoiceCommandParser.Command.ASK_ASSISTANT, VoiceCommandParser.parse(phrase));
    }
    assertEquals(VoiceCommandParser.Command.ASK_ASSISTANT, VoiceCommandParser.parsePartial("asistana sor"));
    // Settings, stop and help keep priority; "asistan" alone stays unknown.
    assertEquals(VoiceCommandParser.Command.ASSISTANT_SETTINGS, VoiceCommandParser.parse("asistan ayarlarını aç"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("asistanla konuşmayı durdur"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parse("asistan"));
  }

  @Test
  public void dispatchesUnambiguousPartialsImmediately() {
    assertEquals(VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parsePartial("oku"));
    assertEquals(VoiceCommandParser.Command.DETECT_COLOR, VoiceCommandParser.parsePartial("renk"));
    assertEquals(VoiceCommandParser.Command.TOGGLE_FLASH, VoiceCommandParser.parsePartial("flaş"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parsePartial("dur"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("bir"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("çevre"));
  }

  @Test
  public void answersEverydayQuestionsWithoutCameraOrNetwork() {
    assertEquals(VoiceCommandParser.Command.TIME, VoiceCommandParser.parse("Saat kaç?"));
    assertEquals(VoiceCommandParser.Command.TIME, VoiceCommandParser.parse("saati söyle"));
    assertEquals(VoiceCommandParser.Command.DATE, VoiceCommandParser.parse("Bugün günlerden ne"));
    assertEquals(VoiceCommandParser.Command.DATE, VoiceCommandParser.parse("Bugünün tarihi ne"));
    assertEquals(VoiceCommandParser.Command.DATE, VoiceCommandParser.parse("Ayın kaçı"));
    assertEquals(VoiceCommandParser.Command.BATTERY, VoiceCommandParser.parse("Pil ne kadar kaldı"));
    assertEquals(VoiceCommandParser.Command.BATTERY, VoiceCommandParser.parse("Şarjım var mı"));
    assertEquals(VoiceCommandParser.Command.HELP, VoiceCommandParser.parse("Yardım menüsü"));
    assertEquals(VoiceCommandParser.Command.HELP, VoiceCommandParser.parse("Ne yapabilirsin?"));
    assertEquals(
        VoiceCommandParser.Command.FIND_BRACELET, VoiceCommandParser.parse("Bilekliğim nerede"));
    assertEquals(
        VoiceCommandParser.Command.FIND_BRACELET, VoiceCommandParser.parse("bilekliğimi bul"));
    assertEquals(VoiceCommandParser.Command.FIND_LIGHT, VoiceCommandParser.parse("Işığı bul"));
    assertEquals(VoiceCommandParser.Command.FIND_LIGHT, VoiceCommandParser.parse("Işık nerede"));
    assertEquals(VoiceCommandParser.Command.CHECK_LIGHT, VoiceCommandParser.parse("Işık"));
    assertEquals(
        VoiceCommandParser.Command.SHARE_LOCATION, VoiceCommandParser.parse("Konumumu paylaş"));
    assertEquals(VoiceCommandParser.Command.LOCATION, VoiceCommandParser.parse("Bugün neredeyim"));
  }

  @Test
  public void parsesNewDailyLifeAndTargetedQaCommands() {
    assertEquals(VoiceCommandParser.Command.SUMMARY_LAST, VoiceCommandParser.parse("Son okunanı özetle"));
    assertEquals(VoiceCommandParser.Command.REPEAT_SLOW, VoiceCommandParser.parse("Yavaş tekrar"));
    assertEquals(VoiceCommandParser.Command.SILENT_CLOCK, VoiceCommandParser.parse("Sessiz saat"));
    assertEquals(VoiceCommandParser.Command.TOGGLE_QUIET_MODE, VoiceCommandParser.parse("Okul modu"));
    assertEquals(VoiceCommandParser.Command.TOGGLE_QUIET_MODE, VoiceCommandParser.parse("Sessiz mod"));
    assertEquals(VoiceCommandParser.Command.WEAR_GUIDE, VoiceCommandParser.parse("Takma rehberi"));
    assertEquals(VoiceCommandParser.Command.SOS_CAREGIVER, VoiceCommandParser.parse("Acil yardım"));
    assertEquals(VoiceCommandParser.Command.ASK_EXPIRY, VoiceCommandParser.parse("Son kullanma tarihi ne"));
    assertEquals(VoiceCommandParser.Command.ASK_PRICE, VoiceCommandParser.parse("Fiyatı ne kadar"));
    assertEquals(VoiceCommandParser.Command.ASK_DOSAGE, VoiceCommandParser.parse("Dozajı ne"));
    assertEquals(VoiceCommandParser.Command.ASK_ALLERGEN, VoiceCommandParser.parse("Alerjen var mı"));

    // Conservative partials for new commands
    assertEquals(VoiceCommandParser.Command.ASK_EXPIRY, VoiceCommandParser.parsePartial("son kullanma"));
    assertEquals(VoiceCommandParser.Command.SUMMARY_LAST, VoiceCommandParser.parsePartial("özetle"));
    assertEquals(VoiceCommandParser.Command.REPEAT_SLOW, VoiceCommandParser.parsePartial("yavaş tekrar"));
    assertEquals(VoiceCommandParser.Command.SILENT_CLOCK, VoiceCommandParser.parsePartial("sessiz saat"));
    assertEquals(VoiceCommandParser.Command.TOGGLE_QUIET_MODE, VoiceCommandParser.parsePartial("okul modu"));
    // It may go on with "istemiyorum" or "nasıl çalışıyor": the whole sentence decides.
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("acil yardım"));
  }

  @Test
  public void newQuestionsDoNotStealExistingCommands() {
    // "ne kadar" alone is still the route question; only a battery word makes it BATTERY.
    assertEquals(VoiceCommandParser.Command.REMAINING, VoiceCommandParser.parse("Ne kadar kaldı"));
    assertEquals(VoiceCommandParser.Command.DETECT_COLOR, VoiceCommandParser.parse("Bugün ne renk"));
    // Stop keeps absolute priority even inside a question.
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("Saat kaç dur"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("Acil yardım iptal"));
  }

  @Test
  public void partialsWaitWhenTheQuestionIsStillAmbiguous() {
    // "ışık" may continue as "ışığı bul" or "ışık açık mı": do not fire early.
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("ışık"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("saat"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("konumumu"));
    assertEquals(VoiceCommandParser.Command.TIME, VoiceCommandParser.parsePartial("saat kaç"));
    assertEquals(VoiceCommandParser.Command.BATTERY, VoiceCommandParser.parsePartial("pil"));
    assertEquals(VoiceCommandParser.Command.CHECK_LIGHT, VoiceCommandParser.parsePartial("ışık açık mı"));
    assertEquals(VoiceCommandParser.Command.FIND_LIGHT, VoiceCommandParser.parsePartial("ışığı bul"));
    assertEquals(VoiceCommandParser.Command.LOCATION, VoiceCommandParser.parsePartial("neredeyim"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("yardım"));
  }

  @Test
  public void moneyQuestionsOpenTheBanknoteReaderButPriceLabelsStayPrice() {
    VoiceCommandParser.Command money = VoiceCommandParser.Command.IDENTIFY_MONEY;
    assertEquals(money, VoiceCommandParser.parse("Bu kaç lira?"));
    assertEquals(money, VoiceCommandParser.parse("kaç lira"));
    assertEquals(money, VoiceCommandParser.parse("Parayı tanı"));
    assertEquals(money, VoiceCommandParser.parse("banknot"));
    assertEquals(money, VoiceCommandParser.parse("Bu para ne kadar"));
    assertEquals(money, VoiceCommandParser.parse("Kaç liralık bu"));
    assertEquals(VoiceCommandParser.Command.ASK_PRICE, VoiceCommandParser.parse("Fiyatı kaç lira"));
    assertEquals(VoiceCommandParser.Command.ASK_PRICE, VoiceCommandParser.parse("Kaç TL"));
    assertEquals(VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parse("Bu paragrafı oku"));
    // "para ne kadar" must not fall through to the route question.
    assertEquals(VoiceCommandParser.Command.REMAINING, VoiceCommandParser.parse("Yol ne kadar"));
    assertEquals(money, VoiceCommandParser.parsePartial("bu kaç lira"));
    assertEquals(money, VoiceCommandParser.parsePartial("banknot"));
    assertEquals(VoiceCommandParser.Command.ASK_PRICE, VoiceCommandParser.parsePartial("fiyatı"));
  }

  @Test
  public void qrAndEmergencyCommands() {
    assertEquals(VoiceCommandParser.Command.READ_QR, VoiceCommandParser.parse("Karekodu oku"));
    assertEquals(VoiceCommandParser.Command.READ_QR, VoiceCommandParser.parse("kare kod okut"));
    assertEquals(VoiceCommandParser.Command.READ_QR, VoiceCommandParser.parse("QR kodu oku"));
    assertEquals(VoiceCommandParser.Command.READ_QR, VoiceCommandParser.parsePartial("karekodu"));
    assertEquals(
        VoiceCommandParser.Command.EMERGENCY_CONTACTS, VoiceCommandParser.parse("Acil kişiler"));
    assertEquals(
        VoiceCommandParser.Command.EMERGENCY_CONTACTS,
        VoiceCommandParser.parse("acil numaraları oku"));
    assertEquals(
        VoiceCommandParser.Command.ADD_EMERGENCY_CONTACT,
        VoiceCommandParser.parse("Acil kişi ekle"));
    assertEquals(VoiceCommandParser.Command.DIAL_EMERGENCY, VoiceCommandParser.parse("112'yi ara"));
    assertEquals(VoiceCommandParser.Command.DIAL_EMERGENCY, VoiceCommandParser.parse("Ambulans çağır"));
    // SOS and stop keep their priority.
    assertEquals(VoiceCommandParser.Command.SOS_CAREGIVER, VoiceCommandParser.parse("İmdat"));
    assertEquals(VoiceCommandParser.Command.STOP, VoiceCommandParser.parse("112 iptal"));
  }

  @Test
  public void howMuchToTakeIsNoDistance() {
    for (String said : new String[] {"bundan ne kadar içeyim", "çocuğa kaç damla verilir", "kaç hap içmeliyim"})
      assertEquals(said, VoiceCommandParser.Command.ASK_DOSAGE, VoiceCommandParser.parse(said));
    assertEquals(VoiceCommandParser.Command.REMAINING, VoiceCommandParser.parse("ne kadar yolum kaldı"));
  }

  @Test
  public void pagesAndReadingAreReachedByVoice() {
    is(VoiceCommandParser.Command.GO_BACK, "geri", "geri dön");
    is(VoiceCommandParser.Command.GO_HOME, "ana sayfa", "ana sayfaya dön", "başa dön");
    is(VoiceCommandParser.Command.OPEN_SETTINGS, "ayarlar", "ayarları aç", "ayarlara gir");
    is(VoiceCommandParser.Command.DESCRIBE_PAGE, "bu sayfada ne var", "ekranda ne var", "hangi sayfadayım");
    is(VoiceCommandParser.Command.TOUR, "uygulamayı tanıt", "bana uygulamayı anlat");
    is(VoiceCommandParser.Command.NEXT_SENTENCE, "sonraki cümle", "sonraki cümleyi oku", "devam et");
    is(VoiceCommandParser.Command.PREVIOUS_SENTENCE, "önceki cümle", "bir önceki cümleyi tekrar oku");
    is(VoiceCommandParser.Command.SPELL, "harf harf söyle", "harf harf oku", "hecele", "kodla");
    is(VoiceCommandParser.Command.NAME_THING, "bunun adı biber salçası", "buna tuz de", "bunu siyah gömlek diye kaydet");
    is(VoiceCommandParser.Command.MY_THINGS, "ad verdiğim eşyalar", "eşyalarımı aç");
    is(VoiceCommandParser.Command.FASTER, "daha hızlı konuş", "hızlı konuş");
    is(VoiceCommandParser.Command.SLOWER, "daha yavaş konuş", "yavaş konuş");
    is(VoiceCommandParser.Command.SCREEN_VOICE, "dokunduğumu söyle");
  }

  @Test
  public void theNewWordsTakeNothingFromTheOldOnes() {
    is(VoiceCommandParser.Command.ASSISTANT_SETTINGS, "asistan ayarları");
    is(VoiceCommandParser.Command.SETUP_BRACELET, "bileklik ayarları");
    is(VoiceCommandParser.Command.INSTANT_READ, "bu sayfayı oku", "yazıyı oku");
    is(VoiceCommandParser.Command.REPEAT_SLOW, "yavaş oku", "yavaş tekrar söyle");
    is(VoiceCommandParser.Command.NEXT_STEP, "sıradaki adım");
    is(VoiceCommandParser.Command.LOCATION, "neredeyim");
    is(VoiceCommandParser.Command.STOP, "geri sayımı durdur");
    is(VoiceCommandParser.Command.UNKNOWN, "bunun adı ne", "yarın hava nasıl", "gömleği geri verdim");
    // An emergency is never a page or a name.
    is(VoiceCommandParser.Command.SOS_CAREGIVER, "acil yardım");
    assertNotEquals(VoiceCommandParser.Command.NAME_THING, VoiceCommandParser.parse("bunun adı düştüm yardım edin"));
  }

  @Test
  public void aHalfHeardSentenceIsNotCutShortByAWordInIt() {
    assertEquals(VoiceCommandParser.Command.NEXT_SENTENCE, VoiceCommandParser.parsePartial("sonraki cümleyi oku"));
    assertEquals(VoiceCommandParser.Command.PREVIOUS_SENTENCE, VoiceCommandParser.parsePartial("önceki cümleyi tekrar"));
    assertEquals(VoiceCommandParser.Command.SPELL, VoiceCommandParser.parsePartial("harf harf oku"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("bunun adı renk"));
    assertEquals(VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial("buna tekrar"));
    assertEquals(VoiceCommandParser.Command.INSTANT_READ, VoiceCommandParser.parsePartial("bunu oku"));
  }

  /** The words of a call as part of a name: the drill, the contacts and the page are commands, a thing is asked about. */
  @Test
  public void whatIsOnlyNamedAfterACallIsNoCall() {
    String[][] said = {
        {"EMERGENCY_DRILL", "acil yardım tatbikatı yap", "acil yardım tatbikatı", "Acil yardım tatbikatını başlat.", "acil yardım tatbikat yap",
            "acil durum tatbikatı yap", "imdat tatbikatı yapalım", "lütfen acil yardım tatbikatı yapar mısın", "tatbikat yap"},
        {"EMERGENCY_CONTACTS", "acil yardım kişilerini göster", "acil yardım kişilerimi oku", "acil yardım kişilerini açar mısın",
            "bana acil yardım kişilerimi söyle", "acil yardım kişisini sil", "acil kişiler"},
        {"ADD_EMERGENCY_CONTACT", "acil yardım kişisi ekle", "acil yardım kişilerine ekle", "acil kişi ekle"},
        {"EMERGENCY_PAGE", "acil yardım menüsünü aç", "acil yardım menüsü", "acil yardım sayfasını aç", "acil yardım ekranını göster", "acil yardım sayfasına git",
            "acil yardım ayarlarını aç", "acil yardım ayarı", "acil yardım ayarları", "acil durum menüsünü aç"},
        {"CONFIRM_SOS", "imdat freni yazısını oku", "imdat çekici yazısını oku", "imdat kolu yazısını okur musun", "acil yardım levhasını oku",
            "acil yardım yazısını oku", "imdat yazısını oku", "acil yardım mesajını oku", "acil yardım çantası"}};
    StringBuilder wrong = new StringBuilder();
    for (String[] row : said)
      for (int i = 1; i < row.length; i++) {
        String got = VoiceCommandParser.parse(row[i]).name();
        if (!got.equals(row[0])) wrong.append(row[i]).append(" → ").append(got).append(", not ").append(row[0]).append('\n');
      }
    assertEquals("", wrong.toString());
  }

  /** The same words with anything else beside them stay the call they were. */
  @Test
  public void aCallBesideANameStaysACall() {
    is(VoiceCommandParser.Command.SOS_CAREGIVER, "acil yardım", "imdat", "acil yardım kişilerime haber ver", "acil yardım kişilerine mesaj gönder",
        "acil yardım kişilerimi ara", "acil yardım kişileri çağır", "acil yardım kişilerimi", "acil yardım tatbikat değil", "acil yardım bu tatbikat değil düştüm", "acil yardım tatbikatı yapıyoruz ama düştüm",
        "tatbikat yaparken düştüm yardım edin", "imdat kolu sıkıştı", "imdat kapısı açılmıyor", "imdat kapıyı aç", "imdat kapıyı açın", "imdat çıkışı göster",
        "acil yardım mesajı gönder", "acil yardım menüsünü aç düştüm", "acil yardım göster", "acil yardım aç", "acil yardım oku", "acil yardım ekibi çağır",
        "acil yardım kişilerini göster düştüm", "imdat freni yazısını oku yardım edin",
        "bana acil yardım ayarla", "acil yardım ayarlayın", "acil yardım ayarla");
    is(VoiceCommandParser.Command.STOP, "acil yardım istemiyorum");
    // While the question is open the name of a page is no yes, and the drill does not hide it.
    for (String said : new String[] {"acil yardım menüsünü aç", "acil yardım kişilerini göster", "acil yardım tatbikatı yap"})
      assertEquals(said, SosQuestion.Next.AGAIN, new SosQuestion("göğsüm ağrıyor").hear(said));
    for (String said : new String[] {"acil yardım", "acil yardım evet", "evet acil yardım gönder"})
      assertEquals(said, SosQuestion.Next.START, new SosQuestion("göğsüm ağrıyor").hear(said));
  }

  private static void is(VoiceCommandParser.Command want, String... said) {
    for (String s : said) assertEquals(s, want, VoiceCommandParser.parse(s));
  }
}
