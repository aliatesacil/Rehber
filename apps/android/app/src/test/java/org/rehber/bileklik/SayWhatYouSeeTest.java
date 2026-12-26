package org.rehber.bileklik;

import static org.junit.Assert.*;

import org.junit.Test;

/** Whatever a row is called, "Konuş" and its name do the same as touching it. */
public class SayWhatYouSeeTest {
  @Test
  public void everyRowCanBeSpoken() {
    StringBuilder unknown = new StringBuilder();
    for (AppMap.Item i : AppMap.Item.values()) {
      // A cry for help or a stop is that first, whatever the row is called.
      switch (VoiceCommandParser.parse(i.title)) {
        case SOS_CAREGIVER:
        case DIAL_EMERGENCY:
        case STOP:
          assertNull(AppMap.chosen(i.title));
          break;
        default:
          if (AppMap.chosen(i.title) != i) unknown.append(i).append(" (").append(i.title).append(")\n");
      }
    }
    assertEquals("", unknown.toString());
  }

  @Test
  public void theWaysPeopleSayIt() {
    assertEquals(AppMap.Item.OPEN_ROUTE, AppMap.spoken("yol sayfasını aç"));
    assertEquals(AppMap.Item.OPEN_BRACELET, AppMap.spoken("Bileklik sayfası"));
    assertEquals(AppMap.Item.SPEED, AppMap.spoken("konuşma hızını aç"));
    assertEquals("the recogniser drops Turkish letters", AppMap.Item.DIAGNOSTICS, AppMap.spoken("sorun giderme."));
    assertEquals(AppMap.Item.ROUTES, AppMap.spoken("kayitli rotalarim"));
  }

  @Test
  public void aRowIsNotCutShortWhileItIsBeingSaid() {
    for (AppMap.Item i : new AppMap.Item[] {
        AppMap.Item.OPEN_READ, AppMap.Item.PICK_PHOTO, AppMap.Item.TAKE_PHOTO, AppMap.Item.PHONE_FREE})
      assertEquals(i.title, VoiceCommandParser.Command.UNKNOWN, VoiceCommandParser.parsePartial(i.title));
  }

  @Test
  public void aSentenceIsNotARow() {
    for (String s : new String[] {"", "yol tarifi ver", "bileklik ne kadar", "paylaşmayı sevmem", "tanıdık biri var mı"})
      assertNull(s, AppMap.spoken(s));
  }
}
