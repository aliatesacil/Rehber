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
    assertEquals(VoiceCommandParser.Command.HELP, VoiceCommandParser.parse("Yardım"));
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
    assertEquals(VoiceCommandParser.Command.SOS_CAREGIVER, VoiceCommandParser.parsePartial("acil yardım"));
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
    assertEquals(VoiceCommandParser.Command.HELP, VoiceCommandParser.parsePartial("yardım"));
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
}
