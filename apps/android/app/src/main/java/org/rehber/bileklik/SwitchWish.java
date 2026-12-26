package org.rehber.bileklik;

import java.util.regex.Pattern;
import org.rehber.bileklik.VoiceCommandParser.Command;

/**
 * "Sessiz modu kapat", "flaş açık mı": which thing that is on or off a sentence names, and what it
 * wants of it. "Kapat", "durdur" and "istemiyorum" never turn something on, a question changes
 * nothing, and "kapatma" leaves things as they are. Only the name and nothing else ("sessiz mod")
 * flips it, like touching its row; a name in passing ("flaş patladı") is answered with how it is.
 */
final class SwitchWish {
  enum Turn {
    ON,
    OFF,
    /** "Kapatma", "açma": as it is. */
    LEAVE,
    /** "Açık mı", "nasıl açılır", or no wish at all: say how it is. */
    ASK,
    /** The name alone. */
    FLIP;

    boolean changes(boolean on) {
      return this == FLIP || (this == ON && !on) || (this == OFF && on);
    }
  }

  /** The switches: every AppMap row of that kind, and the camera's light. */
  enum Thing {
    FLASH(null, Command.TOGGLE_FLASH, "Flaş", "fla[şs]|fener|el feneri", "(?:fla[şs]|fener(?!bah))\\p{L}*", null, null),
    SOUNDS(
        AppMap.Item.SOUND_MONITOR, Command.TOGGLE_SOUND_MONITOR, "Çevre seslerini dinleme",
        "[çc]evre ses(?:i|leri)(?: tan[ıi]ma)?|ses tan[ıi]ma",
        "[çc]evre(?:deki)? ses\\p{L}*|ses(?:leri)? tan[ıi]ma\\p{L}*|alarm(?:lar[ıi])? dinle\\p{L}*",
        "dinle|dinlesin|dinlemeye", "dinleme|dinlemesin|dinlemeyin"),
    RECORD(
        AppMap.Item.RECORD, Command.SWITCH_ROW, "Rota kaydı", null,
        "rota kayd\\p{L}*", "yap", "yapma"),
    BACKGROUND(
        AppMap.Item.BACKGROUND, Command.SWITCH_ROW, "Arka planda çalışma", null,
        "arka planda [çc]al[ıi][şs]\\p{L}*", "[çc]al[ıi][şs]|[çc]al[ıi][şs]s[ıi]n", "[çc]al[ıi][şs]mas[ıi]n"),
    IMPORTANT_FIRST(
        AppMap.Item.IMPORTANT_FIRST, Command.SWITCH_ROW, "Önemli bilgiyi önce söyleme", null,
        "[öo]nemli bilgi\\p{L}* (?:[öo]nce|ba[şs]ta)\\p{L}*", "s[öo]yle|s[öo]ylesin|oku", "s[öo]yleme|s[öo]ylemesin|okuma"),
    QUIET(
        AppMap.Item.QUIET, Command.TOGGLE_QUIET_MODE, "Sessiz mod", "sessiz mod|(?:okul|toplant[ıi]) modu",
        "(?:sessiz|okul|toplant[ıi]) mod\\p{L}*", "ge[çc]|gir|al", null),
    SELF_VOICE(
        AppMap.Item.SELF_VOICE, Command.SCREEN_VOICE, "Dokunduğunu söyleme", null,
        "dokundu[ğg]umu (?:s[öo]yl[eüu]|oku)\\p{L}*", "s[öo]yle|oku", "s[öo]yleme|okuma"),
    // Not "ekran dondu": the letters count here.
    ROTATE(
        AppMap.Item.ROTATE, Command.SWITCH_ROW, "Ekranın dönmesi", null,
        "ekran\\p{L}* (?:otomatik )?dön\\p{L}*", "dönsün|döndür|dönebilsin", "dönmesin|döndürme");

    /** Null: not a row of the main screen. */
    final AppMap.Item row;
    final Command command;
    /** Its name in an answer: "… zaten açık." */
    final String spoken;
    private final Pattern named, on, off;
    /** What it is called besides the title of its row, or null. */
    private final String names;

    /** {@code on}, {@code off}: verbs of its own ("dinle", "dinleme") that stand for aç and kapat. */
    Thing(AppMap.Item row, Command command, String spoken, String names, String named, String on, String off) {
      this.row = row;
      this.command = command;
      this.spoken = spoken;
      this.names = names;
      this.named = words(named);
      this.on = on == null ? null : words(on);
      this.off = off == null ? null : words(off);
    }

    /** The sentence is this name and nothing else. */
    private boolean isNamed(String s) {
      return (names != null && s.matches(names)) || (row != null && s.equals(VoiceCommandParser.normalize(row.title)));
    }
  }

  private static final String ASKED = "(?:[ae]r|[ıiuü]r|abilir|ebilir|m[ae]z) m[ıi]s[ıi]n(?:[ıi]z)?";
  private static final String ENDINGS =
      "(?:" + ASKED + "|sana|[ıi]n(?:[ıi]z)?|al[ıi]m|[ıi]ver|s[ıi]n|[ıi]ls[ıi]n|t[ıi]r|mak|mam? laz[ıi]m)?";
  private static final Pattern ON =
      words(
          "(?:a[çc]|yak|ba[şs]lat|[çc]al[ıi][şs]t[ıi]r|etkinle[şs]tir)" + ENDINGS
              + "|ba[şs]la|ba[şs]las[ıi]n|yans[ıi]n|devreye al|aktif et|a[çc][ıi]k (?:olsun|kals[ıi]n|dursun|tut)");
  private static final Pattern OFF =
      words(
          "(?:kapat|kapa|s[öo]nd[üu]r|bitir|sonland[ıi]r|[çc][ıi]k|durdur|kald[ıi]r|iptal e[td])" + ENDINGS
              + "|iptal(?! et| ed| ol)|iptal olsun|kapans[ıi]n|s[öo]ns[üu]n|s[öo]nd[üu]r[üu]n|devre d[ıi][şs][ıi] b[ıi]rak|devreden [çc][ıi]kar"
              + "|kapal[ıi] (?:olsun|kals[ıi]n|dursun|tut)"
              + "|\\p{L}+m[ae]y[ıi] (?:b[ıi]rak|kes)|\\p{L}+m[ae]kt[ae]n vazge[çc]");
  private static final Pattern LEAVE =
      words(
          "(?:a[çc]|yak|ba[şs]lat|kapat|kapa|s[öo]nd[üu]r|bitir|[çc][ıi]k|durdur|kald[ıi]r|iptal et|a[çc][ıi]l|kapan|yan|s[öo]n|kapat[ıi]l)m[ae]"
              + "(?:y[ıi]n(?:[ıi]z)?|s[ıi]n|yal[ıi]m|yelim)?|iptal olmas[ıi]n");
  private static final Pattern STATE_ASKED =
      words(
          "(?:a[çc][ıi]k|kapal[ıi])(?: \\p{L}+)? m[ıi]\\p{L}*|\\p{L}+(?:d[ıiuü]|m[ıiuü][şs]|yor|ay[ıi]m|eyim|sam|sem) m[ıiuü]\\p{L}*"
              + "|nas[ıi]l|neden|niye|ni[çc]in|nedir|ne|durumu");
  private static final Pattern QUESTION = words("m[ıiuü]|m[ıiuü]s[ıiuü]n|m[ıiuü]y[ıiuü]m|m[ıiuü]d[ıiuü]r|m[ıiuü]yd[ıiuü]|hangi|ka[çc]");

  /** "Açmanı", "kapatmayı", "açmamanı": the verb as a noun, before a wish. */
  private static final String AS_NOUN = "(?:m[ae])?m[ae](?:k|y[ıiae]|[ns][ıi]?\\p{L}*)";
  private static final Pattern TO_TURN_ON = words("(?:a[çc]|a[çc][ıi]l|yak|yan|ba[şs]lat|ba[şs]la|[çc]al[ıi][şs]t[ıi]r|etkinle[şs]tir)" + AS_NOUN);
  private static final Pattern TO_TURN_OFF =
      words("(?:kapat|kapat[ıi]l|kapa|kapan|s[öo]nd[üu]r|s[öo]n|bitir|sonland[ıi]r|[çc][ıi]k|durdur|kald[ıi]r|iptal et)" + AS_NOUN);
  private static final Pattern WANTED =
      words("istiyor(?:um|uz)|isteri[mz]|olsun|laz[ıi]m|gerek|gerekli|gerekiyor|\\p{L}+m[ae]y[ıi] unutma(?:y[ıi]n)?");
  private static final Pattern UNWANTED =
      words("istemiyor(?:um|uz)|istemem|istemeyiz|(?:ol|kal|dur)mas[ıi]n|gerek yok|gerekmiyor|gerekmez|gereksiz|laz[ıi]m de[ğg]il"
          + "|fla[şs]s[ıi]z|\\p{L}+m[ae]m[ae](?:k|n[ıi](?:z[ıi])?|s[ıi]n[ıi])");
  private static final Pattern SPOKEN_TO_THE_PHONE = words("dur|sus");
  /** "Flaşı aç demedim": taken back, whatever it was. */
  private static final Pattern UNSAID = words("dem(?:edi[mk]|iyor(?:um|uz))");
  /** "Açmaktan vazgeç": neither the one nor the other is done. */
  private static final Pattern GIVEN_UP =
      words("(?:a[çc]|yak|ba[şs]lat|kapat|kapa|s[öo]nd[üu]r|bitir|durdur|kald[ıi]r)m[ae]kt[ae]n vazge[çc]\\p{L}*");
  private static final Pattern STAYS_OFF = words("kapal[ıi] (?:ol|kal|dur)\\p{L}*");

  /** "Flaşı …": the recogniser broke off before the verb, which may have been "kapat". */
  private static final Pattern UNFINISHED =
      Pattern.compile("(?:fla[şs][ıi]|(?<!el )feneri|sessiz modu|sesini|sesleri|seslerini|kayd[ıi]n[ıi])$");

  final Thing thing;
  final Turn turn;

  private SwitchWish(Thing thing, Turn turn) {
    this.thing = thing;
    this.turn = turn;
  }

  /** Null when no switch is named, or a row only beside other words ("rota kaydını paylaş"). */
  static SwitchWish in(String said) {
    String s = VoiceCommandParser.normalize(said);
    for (Thing t : Thing.values()) {
      if (!t.named.matcher(s).find()) continue;
      Turn turn = turn(t, s);
      if (turn == null && t.isNamed(s)) turn = Turn.FLIP;
      // The words of these three were a command on their own before: they are answered.
      if (turn == null && (t == Thing.FLASH || t == Thing.SOUNDS || t == Thing.QUIET)) turn = Turn.ASK;
      return turn == null ? null : new SwitchWish(t, turn);
    }
    return null;
  }

  /** "Flaşı durdur", "sessiz mod iptal": the stop word is the switch's; "dur" and "sus" never are. */
  static boolean stopsOnlyASwitch(String said) {
    SwitchWish wish = in(said);
    return wish != null && wish.turn == Turn.OFF
        && !SPOKEN_TO_THE_PHONE.matcher(VoiceCommandParser.normalize(said)).find();
  }

  /** The switch of a row, for a touch. */
  static Thing of(AppMap.Item row) {
    for (Thing t : Thing.values()) if (t.row == row) return t;
    throw new IllegalArgumentException(row + " is no switch");
  }

  Command command() {
    return thing.command;
  }

  /** Null: nothing is wanted. */
  private static Turn turn(Thing t, String s) {
    if (UNSAID.matcher(s).find() || GIVEN_UP.matcher(s).find()) return Turn.LEAVE;
    if (STATE_ASKED.matcher(s).find()) return Turn.ASK;
    boolean toOn = TO_TURN_ON.matcher(s).find(), toOff = TO_TURN_OFF.matcher(s).find();
    if (UNWANTED.matcher(s).find() && !QUESTION.matcher(s).find()) {
      if (toOn || toOff || LEAVE.matcher(s).find()) return Turn.LEAVE;
      return STAYS_OFF.matcher(s).find() ? Turn.ON : Turn.OFF;
    }
    boolean wanted = WANTED.matcher(s).find() && !QUESTION.matcher(s).find();
    if (wanted && toOn != toOff) return toOn ? Turn.ON : Turn.OFF;
    int on = last(ON, s), off = last(OFF, s);
    if (on >= 0 || off >= 0) return on > off ? Turn.ON : Turn.OFF;
    if (LEAVE.matcher(s).find()) return Turn.LEAVE;
    if (t.off != null && t.off.matcher(s).find()) return Turn.OFF;
    if (t.on != null && t.on.matcher(s).find()) return Turn.ON;
    if (wanted) return Turn.ON;
    return QUESTION.matcher(s).find() || UNFINISHED.matcher(s).find() ? Turn.ASK : null;
  }

  /** What is said when nothing changes: "Sessiz mod zaten kapalı.", or only how it is. */
  static String state(Thing thing, Turn turn, boolean on) {
    boolean already = turn == Turn.ON || turn == Turn.OFF;
    return thing.spoken + (already ? " zaten" : "") + (on ? " açık." : " kapalı.");
  }

  private static int last(Pattern p, String s) {
    int at = -1;
    for (java.util.regex.Matcher m = p.matcher(s); m.find(); ) at = m.start();
    return at;
  }

  /** Whole words only; {@code \b} does not know Turkish letters on every Android version. */
  private static Pattern words(String any) {
    return Pattern.compile("(?<!\\p{L})(?:" + any + ")(?!\\p{L})");
  }
}
