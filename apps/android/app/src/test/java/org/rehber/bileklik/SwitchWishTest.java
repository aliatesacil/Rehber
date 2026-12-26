package org.rehber.bileklik;

import static org.junit.Assert.*;

import java.util.EnumMap;
import java.util.Map;
import org.junit.Test;
import org.rehber.bileklik.SwitchWish.Thing;
import org.rehber.bileklik.SwitchWish.Turn;
import org.rehber.bileklik.VoiceCommandParser.Command;

/** What is said about a thing that is on or off does what it says, and a question changes nothing. */
public class SwitchWishTest {
  /** Turn on, turn off, do not turn off, a question: as people say it about each switch. */
  private static final Map<Thing, String[][]> SAID = new EnumMap<>(Thing.class);

  static {
    SAID.put(Thing.FLASH, new String[][] {
        {"flaşı aç", "flaş aç", "feneri yak", "flaşı açar mısın", "flaşı açabilir misin", "flaşı açmayı unutma", "flaşı açmanı istiyorum", "flaş kapalı kalmasın"},
        {"flaşı kapat", "flaş kapat", "feneri söndür", "flaşı söndür", "flaşı kapatır mısın", "fener kapansın",
            "flaşı durdur", "flaşı iptal et", "flaşa gerek yok", "flaş istemiyorum", "flaş olmasın", "flaşı kapatmayı unutma",
            "flaşı kapatmanı istiyorum", "flaş gerekmiyor", "flaşın açık kalmasını istemiyorum", "flaşsız olsun"},
        {"flaşı kapatma", "feneri söndürme", "flaş kapanmasın", "flaşı açma", "flaşı açmanı istemiyorum", "flaşı açmana gerek yok",
            "flaşı kapatmanı istemiyorum", "flaşı kapatmana gerek yok", "flaşı durdurma", "flaşı iptal etme", "flaşı açmamanı istiyorum",
            "flaşı kapatmamanı istiyorum", "flaş iptal olmasın"},
        {"flaş kapalı mı", "flaş açık mı", "fener yanıyor mu", "flaş nasıl açılır", "flaş açıldı mı", "flaş patladı", "flaş haber",
            "fener alayı", "flaş gerekiyor mu", "flaşı istemiyor musun", "flaş açık", "flaşı açarsan kızarım"}});
    SAID.put(Thing.SOUNDS, new String[][] {
        {"çevre seslerini dinle", "alarm dinle", "çevre sesini aç", "ses tanımayı başlat", "alarm dinlemeyi aç", "çevre seslerini dinlemeyi aç"},
        {"çevre seslerini dinlemeyi kapat", "çevre sesini kapat", "ses tanımayı kapat", "alarm dinlemeyi kapat", "çevre seslerini dinleme", "çevre seslerini dinlemeyi bırak",
            "çevre seslerini dinlemeyi durdur", "ses tanımayı iptal et", "çevre seslerini dinlemeni istemiyorum", "çevre seslerini dinlememeni istiyorum", "ses tanımaya gerek yok"},
        {"çevre sesini kapatma", "ses tanımayı kapatma", "çevre seslerini dinlemeyi kapatmanı istemiyorum"},
        {"çevre sesi kapalı mı", "çevre seslerini dinliyor musun", "ses tanıma açık mı", "çevre sesi çok yüksek"}});
    SAID.put(Thing.RECORD, new String[][] {
        {"rota kaydını aç", "rota kaydını başlat", "rota kaydı yap", "rota kaydına başla"},
        {"rota kaydını kapat", "rota kaydını bitir", "rota kaydı kapat", "rota kaydını durdur", "rota kaydını iptal et", "rota kaydı istemiyorum"},
        {"rota kaydını kapatma", "rota kaydını bitirme"},
        {"rota kaydı kapalı mı", "rota kaydı açık mı", "rota kaydı sürüyor mu"}});
    SAID.put(Thing.BACKGROUND, new String[][] {
        {"arka planda çalış", "arka planda çalışmayı aç", "arka planda çalışsın"},
        {"arka planda çalışmayı kapat", "arka planda çalış kapat", "arka planda çalışmasın", "arka planda çalışmayı bırak",
            "arka planda çalışmayı durdur", "arka planda çalışmasını istemiyorum", "arka planda çalışmaya gerek yok"},
        {"arka planda çalışmayı kapatma"},
        {"arka planda çalışma kapalı mı", "arka planda çalışıyor mu"}});
    SAID.put(Thing.IMPORTANT_FIRST, new String[][] {
        {"önemli bilgi önce aç", "önemli bilgiyi önce söyle", "önemli bilgiyi önce söylemeyi aç"},
        {"önemli bilgi önce kapat", "önemli bilgiyi önce söyleme", "önemli bilgiyi önce söylemeyi kapat"},
        {"önemli bilgi önce kapatma"},
        {"önemli bilgi önce kapalı mı", "önemli bilgi önce açık mı"}});
    SAID.put(Thing.QUIET, new String[][] {
        {"sessiz modu aç", "sessiz mod istiyorum", "sessiz mod olsun", "sessiz modu açmayı unutma", "sessiz moda geç", "okul modunu aç", "toplantı moduna gir", "sessiz mod açılsın"},
        {"sessiz modu kapat", "sessiz moddan çık", "okul modunu kapat", "sessiz mod kapansın",
            "sessiz mod istemiyorum", "sessiz mod olmasın", "sessiz modu kaldır", "sessiz modu durdur", "sessiz mod iptal",
            "sessiz modu iptal eder misin", "sessiz moda gerek yok", "okul modunu istemiyorum"},
        {"sessiz modu kapatma", "sessiz moddan çıkma", "sessiz moddan çıkmak istemiyorum", "sessiz modu iptal etme"},
        {"sessiz mod kapalı mı", "sessiz mod açık mı", "sessiz modda mıyım", "sessiz mod nedir", "sessiz mod güzelmiş"}});
    SAID.put(Thing.SELF_VOICE, new String[][] {
        {"dokunduğumu söyle", "dokunduğumu söylemeyi aç", "dokunduğumu söyle aç"},
        {"dokunduğumu söylemeyi kapat", "dokunduğumu söyle kapat", "dokunduğumu söyleme", "dokunduğumu okumayı bırak", "dokunduğumu söylemeni istemiyorum"},
        {"dokunduğumu söylemeyi kapatma"},
        {"dokunduğumu söyleme kapalı mı", "dokunduğumu söylüyor musun"}});
    SAID.put(Thing.ROTATE, new String[][] {
        {"ekran dönsün", "ekran dönmesini aç", "ekranı döndür", "ekran dönsün aç"},
        {"ekran dönsün kapat", "ekranın dönmesini kapat", "ekran dönmesin", "ekran dönmeyi kapat", "ekranın dönmesini istemiyorum"},
        {"ekranın dönmesini kapatma"},
        {"ekran dönmesi kapalı mı", "ekran dönüyor mu"}});
  }

  @Test
  public void everySwitchOfTheAppIsKnown() {
    for (AppMap.Item i : AppMap.Item.values())
      if (i.kind == AppMap.Kind.SWITCH) assertSame(i, SwitchWish.of(i).row);
      else assertThrows(IllegalArgumentException.class, () -> SwitchWish.of(i));
    assertEquals(Thing.values().length, SAID.size());
  }

  @Test
  public void eachWishTimesEachState() {
    StringBuilder wrong = new StringBuilder();
    Turn[] meant = {Turn.ON, Turn.OFF, Turn.LEAVE, Turn.ASK};
    for (Thing t : Thing.values())
      for (int k = 0; k < 4; k++)
        for (String said : SAID.get(t)[k])
          for (boolean on : new boolean[] {true, false}) {
            Command c = VoiceCommandParser.parse(said);
            SwitchWish w = SwitchWish.in(said);
            boolean after = w != null && w.turn.changes(on) ? !on : on;
            boolean expected = k == 0 || (k != 1 && on);
            if (w == null || w.thing != t || w.turn != meant[k] || c != t.command || after != expected)
              wrong.append(said).append(on ? " [on]" : " [off]").append(" → ").append(c).append(' ')
                  .append(w == null ? null : w.thing + " " + w.turn).append('\n');
          }
    assertEquals("", wrong.toString());
  }

  /** Said back, or given up: "demedim" takes a wish back, "vazgeç" ends what the verb before it does. */
  @Test
  public void aWishThatIsTakenBackChangesNothing() {
    StringBuilder wrong = new StringBuilder();
    for (String[] s : new String[][] {
        {"LEAVE", "flaşı aç demedim", "flaşı kapat demedim", "sessiz modu aç demedim", "sessiz moda geç demedim ki", "arka planda çalış demedim", "flaşı aç demiyorum",
            "çevre seslerini dinle demedim", "ekranı döndür demedim", "sana flaşı kapat demedim"},
        {"ON", "flaşı aç dedim", "sessiz modu aç dedim sana"},
        {"OFF", "arka planda çalışmaktan vazgeç", "çevre seslerini dinlemekten vazgeç", "dokunduğumu söylemekten vazgeç", "ekranı döndürmekten vazgeç", "flaşı kapat dedim"},
        {"LEAVE", "flaşı açmaktan vazgeç", "sessiz modu kapatmaktan vazgeç", "flaşı kapatmaktan vazgeçtim"}})
      for (int i = 1; i < s.length; i++) {
        SwitchWish w = SwitchWish.in(s[i]);
        if (w == null || !w.turn.name().equals(s[0])) wrong.append(s[i]).append(" → ").append(w == null ? null : w.turn).append(", not ").append(s[0]).append('\n');
      }
    assertEquals("", wrong.toString());
  }

  /** The name on the screen with aç, kapat, kapatma, kapalı mı behind it, however stiff it sounds. */
  @Test
  public void everyRowTitleTakesADirection() {
    String[] ends = {" aç", " kapat", " kapatma", " kapalı mı"};
    Turn[] meant = {Turn.ON, Turn.OFF, Turn.LEAVE, Turn.ASK};
    for (AppMap.Item i : AppMap.Item.values()) {
      if (i.kind != AppMap.Kind.SWITCH) continue;
      for (int k = 0; k < 4; k++) {
        String said = i.title + ends[k];
        assertNotEquals(said, Command.STOP, VoiceCommandParser.parse(said));
        assertEquals(said, meant[k], SwitchWish.in(said).turn);
        assertSame(said, i, SwitchWish.in(said).thing.row);
      }
      assertEquals(i.title, SwitchWish.of(i).command, VoiceCommandParser.parse(i.title));
    }
  }

  @Test
  public void onlyABareNameFlips() {
    for (String said : new String[] {"sessiz mod", "flaş", "Çevre sesi tanıma", "rota kaydı", "önemli bilgi önce", "okul modu", "el feneri"})
      assertEquals(said, Turn.FLIP, SwitchWish.in(said).turn);
    assertTrue(Turn.FLIP.changes(true) && Turn.FLIP.changes(false));
    // "Flaşı kapat" of which only the first word was heard must not turn it on.
    for (String said : new String[] {"flaşı", "sessiz modu", "çevre sesini", "okul modu"})
      assertEquals(said, said.equals("okul modu") ? Turn.FLIP : Turn.ASK, SwitchWish.in(said).turn);
  }

  /** Whatever else is said with the name in it leaves the switch alone. */
  @Test
  public void aNameInPassingChangesNothing() {
    for (String said : new String[] {"flaş patladı", "flaş flaş flaş", "bu flaş çok parlak", "flaş bellek nerede", "sessiz mod ne güzel",
        "telefonun sessiz modu bozuk", "çevre sesleri rahatsız ediyor", "alarm dinledim", "flaş lütfen dikkat", "rota kaydını paylaş"}) {
      SwitchWish w = SwitchWish.in(said);
      assertTrue(said, w == null || (!w.turn.changes(true) && !w.turn.changes(false)));
    }
  }

  @Test
  public void otherSentencesNameNoSwitch() {
    for (String said : new String[] {"", "kapat", "kamerayı kapat", "asistanı kapat", "rota kaydını paylaş", "ekran dondu",
        "fenerbahçe maçı kaçta", "ışığı kapat", "bana önemli bilgi ver", "ekranda ne var", null})
      assertNull(said, SwitchWish.in(said));
    // Stop words keep their meaning, also beside a switch: only "durdur" and "iptal" can belong to one.
    for (String said : new String[] {"durdur", "iptal et", "dur", "kapat", "ışığı kapat", "kaydı durdur", "dur flaşı kapat", "iptal sessiz modu aç", "sus çevre sesini kapat",
        "yönlendirmeyi durdur"})
      assertEquals(said, Command.STOP, VoiceCommandParser.parse(said));
  }

  /** The screens ask for the wish of every such command, also of one that was heard only in part. */
  @Test
  public void everySwitchCommandHasAWish() throws Exception {
    java.util.List<String> sentences = new java.util.ArrayList<>();
    for (String[][] ways : SAID.values()) for (String[] way : ways) sentences.addAll(java.util.Arrays.asList(way));
    for (AppMap.Item i : AppMap.Item.values()) sentences.add(i.title);
    for (String[] row : TextParityTest.rows("emergency_golden.tsv")) sentences.add(row[0]);
    java.util.Set<Command> own = java.util.EnumSet.noneOf(Command.class);
    for (Thing t : Thing.values()) own.add(t.command);
    for (String said : sentences)
      for (int end = 1; end <= said.length(); end++) {
        String part = said.substring(0, end);
        for (Command c : new Command[] {VoiceCommandParser.parse(part), VoiceCommandParser.parsePartial(part)})
          if (own.contains(c)) assertNotNull(part + " " + c, SwitchWish.in(part));
      }
  }

  @Test
  public void theAnswerNamesTheState() {
    assertEquals("Sessiz mod zaten kapalı.", SwitchWish.state(Thing.QUIET, Turn.OFF, false));
    assertEquals("Flaş açık.", SwitchWish.state(Thing.FLASH, Turn.LEAVE, true));
    assertEquals("Rota kaydı kapalı.", SwitchWish.state(Thing.RECORD, Turn.ASK, false));
  }
}
