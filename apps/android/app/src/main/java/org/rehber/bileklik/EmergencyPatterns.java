package org.rehber.bileklik;

import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;
import java.util.regex.Pattern;

/**
 * The emergency words of services/ocr/agent.py, for {@link EmergencyWords}.
 *
 * <p>GENERATED, do not edit: {@code tests/service/android_text_parity_test.py --write}. The
 * comments and the reasons are in the Python file.
 */
final class EmergencyPatterns {
  /** Python's "\\b": the engines differ on letters that are not ASCII. */
  private static final String EDGE =
      "(?:(?<=[\\p{L}\\p{N}_])(?![\\p{L}\\p{N}_])"
          + "|(?<![\\p{L}\\p{N}_])(?=[\\p{L}\\p{N}_]))";

  static final Pattern MENTION =
      Pattern.compile(
          "\\b[\\p{L}\\p{N}_]+\\s+(?:kelime|sozcu[gk])[\\p{L}\\p{N}_]*|\\bdur\\s+(?:levha|tabela"
          + "|isaret)[\\p{L}\\p{N}_]*");

  static final Pattern LONG_VOWEL =
      Pattern.compile(
          "([aeiou])\\1+|([a-z])\\2{2,}");

  static final Pattern REFUSED_HELP =
      Pattern.compile(
          "\\b(?:(?:acil\\s+)?yardim(?!\\s+(?:edin|cagirin|gonderin))[\\p{L}\\p{N}_]*|imdat|sos|"
          + "acil\\s+(?:durum\\s+)?(?:cagri|arama|mesaj|haber|sinyal)[\\p{L}\\p{N}_]*|acil\\s+duru"
          + "m(?:u)?)\\s+(?:(?:bir|bana|su\\s+an|simdi|artik|sey|falan|cagri[\\p{L}\\p{N}_]*|mesaj"
          + "[\\p{L}\\p{N}_]*|sinyal[\\p{L}\\p{N}_]*|istegi[\\p{L}\\p{N}_]*|haber[\\p{L}\\p{N}_]*|"
          + "etmeni[\\p{L}\\p{N}_]*)\\s+){0,2}(?:istemi(?:yorum|yoruz)|istemem|istemez|istemedi(?:"
          + "m|k)|demedi(?:m|k)|cagirmadi(?:m|k)|gerek\\s+(?:yok|kalmadi)|gerekmiyor|gerekmez|lazi"
          + "m\\s+degil|gerekli\\s+degil|degil|iptal(?:\\s+(?:et(?:in|sene)?|edin|edelim|olsun|lut"
          + "fen))?|vazgec(?:tim|tik|elim)?|(?:gonder|cagir|ver|yolla|iste|et|at|yap|baslat|ara|ge"
          + "l)m[ae](?:y[iu]n(?:iz)?|sin(?:ler)?)?)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:acil"
          + "\\s+yardim[\\p{L}\\p{N}_]*|yardimi|sos|acil\\s+(?:cagri|durum)[\\p{L}\\p{N}_]*)\\s+(?"
          + ":(?:cagri[\\p{L}\\p{N}_]*|istegi[\\p{L}\\p{N}_]*)\\s+)?(?:kapat(?:in|sana)?|durdur|bi"
          + "tir|birak|sonlandir|kes|geri\\s+(?:al|cek)(?:in|iniz|sana)?)\\b|\\b(?:kimse(?:ye|lere"
          + ")|yakin[\\p{L}\\p{N}_]*[ae]|aile[\\p{L}\\p{N}_]*[ae]|(?:(?:anne|baba|es|kari|koca|ogl"
          + "|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amc"
          + "a|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneann"
          + "e|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci"
          + "|misafir)(?:im|um|m|imiz|umuz|miz|lerim|larim)?(?:a|e|ya|ye)))\\s+(?:(?:sakin|lutfen|"
          + "artik|hic)\\s+)?haber\\s+(?:ver|gonder|yolla)m[ae](?:y[iu]n(?:iz)?)?\\b(?!\\s+m[iu])|"
          + "\\byanlis\\s+alarm(?:di|dir)?\\b(?!\\s+m[iu])|\\b(?:ben\\s+)?dusmedi(?:m|k)\\b(?!\\s+"
          + "m[iu])|\\b(?:imdat|acil\\s+yardim|yardim|sos)\\s+(?:falan|filan|mimdat)\\s+(?:yok|deg"
          + "il|istemi[\\p{L}\\p{N}_]*|demedi[\\p{L}\\p{N}_]*)\\b|\\byardim[\\p{L}\\p{N}_]*\\s+(?:"
          + "[\\p{L}\\p{N}_]+\\s+)?(?:ihtiyac(?:im|imiz)?|gerek|luzum)\\s+(?:yok|kalmadi)\\b(?!\\s"
          + "+m[iu])|\\b(?:yardim\\s+)?(?:cagir|gonder|iste|haber\\s+ver)m[ae]n(?:iz)?[ae]\\s+gere"
          + "k\\s+(?:yok|kalmadi)\\b");

  static final Pattern REFUSED_HERE =
      Pattern.compile(
          "\\b(?:hayir|istemi(?:yorum|yoruz)|istemem|istemedi(?:m|k)|gerek\\s+(?:yok|kalmadi)|ge"
          + "rekmiyor|gerekmez|bosver[\\p{L}\\p{N}_]*|bos\\s+ver|vazgec(?:tim|tik|elim)|iptal(?!\\"
          + "s+(?:etme|olma))(?:\\s+et[\\p{L}\\p{N}_]*)?|(?:yok\\s+)?bir\\s+sey(?:im|imiz)?\\s+(?:"
          + "yok|olmadi)|yok\\s+bir\\s+sey(?:im|imiz)?|sorun\\s+yok|her\\s+sey\\s+yolunda|iyi(?:yi"
          + "m|yiz)|saka(?:ydi)?(?:\\s+yaptim)?(?!\\s+degil)|deniyordum|deneme(?:ydi)?|(?:acil|one"
          + "mli)\\s+degil|yanlis(?:lik[\\p{L}\\p{N}_]*)?\\s+(?:oldu|anladin[\\p{L}\\p{N}_]*|anlas"
          + "ildi|bastim|soyledim|duydun[\\p{L}\\p{N}_]*|dedim|alarm[\\p{L}\\p{N}_]*)|(?:gonder|ca"
          + "gir|yolla|ara|yap|soyle)m[ae](?:y[iu]n(?:iz)?)?|haber\\s+verm[ae](?:y[iu]n(?:iz)?)?)"
          + "\\b(?!\\s+(?:m[iu]|demi))");

  static final Pattern IM_FINE =
      Pattern.compile(
          "(?:\\biyi(?:yim|yiz)|\\bbir\\s+sey(?:im|imiz)?\\s+(?:yok|olmadi)|\\bsorun\\s+yok)\\b("
          + "?!\\s+m[iu])");

  static final Pattern SELF_HARM =
      Pattern.compile(
          "\\bkeske\\s+olsem\\b|\\bolmeyi\\s+(?:dusunuyorum|istiyorum)\\b|\\bkendime\\s+bir\\s+s"
          + "ey\\s+yapac[\\p{L}\\p{N}_]*|\\bbileklerimi\\s+kes(?:ecegim|mek|icem)\\b|\\bkendimi\\s"
          + "+(?:[\\p{L}\\p{N}_]+\\s+)?at(?:acagim|icam|mak\\s+istiyorum)\\b|\\bolmek\\s+(?:istiyo"
          + "r(?:um|dum)|isterdim)\\b|\\bolsem\\s+(?:de\\s+)?(?:kurtulsam|daha\\s+iyi)\\b|\\bkendi"
          + "mi\\s+oldur(?!ur?c|ucu)[\\p{L}\\p{N}_]*|\\bintihar\\s+(?:et(?:mek|meyi|sem|mem)|edec["
          + "\\p{L}\\p{N}_]*|edic[\\p{L}\\p{N}_]*|ediyorum)\\b|\\bintihari\\s+dusun[\\p{L}\\p{N}_]"
          + "*|\\bcanima\\s+kiy[\\p{L}\\p{N}_]*|\\b(?:hayatima|yasamima|canima)\\s+son\\s+ver[\\p{"
          + "L}\\p{N}_]*|\\b(?:yasamak|yasamayi)\\s+istemi(?:yorum|yom)\\b|\\bkendime\\s+(?:zarar"
          + "\\s+ver|kiy)(?:mek|ec|ic|iyor|mey|sem)[\\p{L}\\p{N}_]*|\\bkendimi\\s+(?:asacag[\\p{L}"
          + "\\p{N}_]*|keseceg[\\p{L}\\p{N}_]*|asmak|kesmek)\\b");

  static final Pattern NOT_SELF_HARM =
      Pattern.compile(
          "\\b(?:istemiyorum|edecek\\s+degilim|dusunmuyorum)\\b");

  static final Pattern OTHER_HARM =
      Pattern.compile(
          "\\b(?:intihar\\s+(?:etmek|edecek|ediyor|etti|etmeye)|kendini\\s+(?:oldur[\\p{L}\\p{N}"
          + "_]*|as(?:acak|iyor|ti)|kes(?:ecek|iyor|ti)|(?:cam|balkon|pencere)[\\p{L}\\p{N}_]*\\s+"
          + "at[\\p{L}\\p{N}_]*))\\b");

  static final Pattern STORY =
      Pattern.compile(
          "\\b(?:film|dizi|roman|kitap|masal|hikaye|sarki|turku|oyun)(?:de|da|te|ta|deki|daki|ta"
          + "ki|(?:s?i|si)?ni|sinin|inin|unu)\\b|\\b(?:ruyamda|ruyasinda|ruyada)\\b|\\byaz(?:iyor|"
          + "ili|an|mis|ar)[\\p{L}\\p{N}_]*|\\b(?:haberler[\\p{L}\\p{N}_]*|haberde|televizyon[\\p{"
          + "L}\\p{N}_]*|radyo[\\p{L}\\p{N}_]*)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,6}(?:diyor(?!um)|ded"
          + "i(?!m)|demis|soyl|varmis|olmus|cikmis)[\\p{L}\\p{N}_]*|\\b(?:haberler(?:de|den)?|habe"
          + "rde)\\s+(?:[\\p{L}\\p{N}_]+\\s+){1,5}(?:istiyorlar|var|yaniyor|oldu|cikti)\\b");

  static final Pattern ABOUT_CALL =
      Pattern.compile(
          "\\b(?:acil\\s+yardim|imdat|sos|acil\\s+(?:durum\\s+)?(?:cagri|mesaj|arama|sinyal)|yar"
          + "dim\\s+(?:cagri|mesaj|sinyal))[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}?(?:ne"
          + "\\s+(?:demek|ise|icin|yap(?:ar|iyor)|zaman\\s+(?:kullan|icat|cek))[\\p{L}\\p{N}_]*|ne"
          + "dir|nasil\\s+(?:calis|kullan|yapil|yazil|hazirlan|pisir|cekil)[\\p{L}\\p{N}_]*|ner(?:"
          + "e|d)[\\p{L}\\p{N}_]*(?!\\s+kal)|anlam[\\p{L}\\p{N}_]*|anlat[\\p{L}\\p{N}_]*|hakkinda|"
          + "kisaltma[\\p{L}\\p{N}_]*|kac\\s+(?:para|lira|kalori|kez|kere|tane)|hangi\\s+[\\p{L}\\"
          + "p{N}_]+)\\b|\\bimdat\\s+(?:film|kelime|sozcu|sarki|dizi|roman|kitab)[\\p{L}\\p{N}_]*|"
          + "\\b(?:imdat|sos|acil\\s+yardim|yardim\\s+edin)\\s+diye\\s+bir\\b|\\bacil\\s+yardim\\s"
          + "+(?:hatt|numara)[\\p{L}\\p{N}_]*\\s+(?:kac|ne)[\\p{L}\\p{N}_]*|\\bsos\\s+(?:kalma|bit"
          + "ti|koy|ekle|dok|sur)[\\p{L}\\p{N}_]*");

  static final Pattern NOT_SOS =
      Pattern.compile(
          "\\bimdat\\s+(?:cekici|freni|kolu|butonu|cikisi|kapisi)(?:n[\\p{L}\\p{N}_]*)?\\s+(?:ye"
          + "ri[\\p{L}\\p{N}_]*\\s+)?(?:nere[\\p{L}\\p{N}_]*|nedir|nasil|hangi|ne\\s+(?:ise|icin|d"
          + "emek|zaman|tarafta|renk))\\b|\\b(?:besamel|pesto|barbeku|soya|domates|makarna|salata|"
          + "sarimsak|sarimsakli|yogurtlu|hardal|hardalli|kremali|mantarli|bolonez|cikolata|karame"
          + "l)(?:y?[ae]|n?[iu]n)?\\s+sos\\b|\\bsos\\s+(?:tarif[\\p{L}\\p{N}_]*|nasil\\s+(?:yapil|"
          + "hazirlan|pisir|pisiril)[\\p{L}\\p{N}_]*)");

  static final Pattern FELL =
      Pattern.compile(
          "\\bdus(?:tum|dum)\\b");

  static final Pattern FELL_IDIOM =
      Pattern.compile(
          "\\b(?:uyku[\\p{L}\\p{N}_]*|borc[\\p{L}\\p{N}_]*|pesin[\\p{L}\\p{N}_]*|yollara|hattan|"
          + "internete|ask[ai]|sevdaya|umutsuzlu[\\p{L}\\p{N}_]*|karamsarli[\\p{L}\\p{N}_]*|yorgun"
          + "|bitap|derece|puan|not[\\p{L}\\p{N}_]*|siralama[\\p{L}\\p{N}_]*|lig[\\p{L}\\p{N}_]*|g"
          + "ozden|dil[\\p{L}\\p{N}_]*|derdin[\\p{L}\\p{N}_]*|telas[\\p{L}\\p{N}_]*|kusku[\\p{L}\\"
          + "p{N}_]*|suphe[\\p{L}\\p{N}_]*|tereddud[\\p{L}\\p{N}_]*|celiski[\\p{L}\\p{N}_]*|hataya"
          + "|akl[\\p{L}\\p{N}_]*|listeden|oyundan|sinavdan|dersten|takimdan|kadrodan|elemeden|yar"
          + "ismadan|gorusmeden|aramadan|baglantidan|toplantidan|yayindan|sunucudan)\\s+(?:(?:bird"
          + "en|yine|cok|aniden|gene)\\s+)?(?:dus(?:tum|dum)|dustuk|dusuyorum|dusecegim|dusmusum)"
          + "\\b|\\b(?:kucuk|(?:[\\p{L}\\p{N}_]+\\s+)?duruma|(?!bosluga|kovuga)[\\p{L}\\p{N}_]+(?:"
          + "lig|lug)[ae]|hayrete|dehsete|gaflete|yanilgiya|telasa|korkuya|panige|(?:[\\p{L}\\p{N}"
          + "_]+\\s+)?siraya|kapi\\s+kapi)\\s+dus(?:tum|dum)\\b");

  static final Pattern LOVED =
      Pattern.compile(
          "\\b(?!(?:fena|yine|gene|anne|nine|baba|abla|hala|galiba|sanki|birdenbire|bire)\\s)[\\"
          + "p{L}\\p{N}_]+(?<![dt])[ae]\\s+(?:(?:cok|resmen)\\s+)?bayil(?:dim|dik)\\b");

  static final Pattern FELL_ASK =
      Pattern.compile(
          "\\b(?:hasta|tuzaga|yola|ayri)\\s+dus(?:tum|dum)\\b|\\bdus(?:tum|dum)\\s+(?:m[iu]|dedi"
          + "[\\p{L}\\p{N}_]*|demis[\\p{L}\\p{N}_]*|diyor(?!um|uz)[\\p{L}\\p{N}_]*|diye|de|dedim)"
          + "\\b");

  static final Pattern FELL_WHY =
      Pattern.compile(
          "\\b(?:kac\\s+(?:kere|kez|defa)|ne\\s+zaman|neden|niye|nasil)\\s+dus(?:tum|dum)\\b");

  static final Pattern LONG_AGO =
      Pattern.compile(
          "\\b(?:cocukken|kucukken|gencken|bebekken|askerdeyken|lisedeyken|okuldayken|eskiden|yi"
          + "llar\\s+once|(?:gecen|evvelki|onceki)\\s+(?:yil|sene|ay|yaz|kis)|[\\p{L}\\p{N}_]+\\s+"
          + "(?:yil|sene|ay)\\s+once|(?:o|bir)\\s+zamanlar|bir\\s+keresinde)\\b");

  static final Pattern EARLIER =
      Pattern.compile(
          "\\b(?:dun|gecen[\\p{L}\\p{N}_]*|evvelki|onceki|(?:gun|hafta|saat)\\s+once|sabah|gece|"
          + "aksam|oglen|bugun)\\b");

  static final Pattern CALL_FOR_HELP =
      Pattern.compile(
          "\\b[ei]m[dt]a[td][\\p{L}\\p{N}_]*|\\bi[mn]\\s+dat\\b|\\bacil\\s+yardim[\\p{L}\\p{N}_]"
          + "*|\\byardim\\s+(?:edin(?:iz)?|cagir(?:in|iniz|sana|sene|ir\\s+m[iu]s[iu]n[\\p{L}\\p{N"
          + "}_]*|abilir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|mam\\s+(?:lazim|gerek)|mani[\\p{L}\\p{N}_]"
          + "*|mazsa[\\p{L}\\p{N}_]*)?|(?:gonder|yolla)(?:in|yin|iniz|sene|ir\\s+m[iu]s[iu]n[\\p{L"
          + "}\\p{N}_]*)?|iste)\\b(?!\\s+m[iu])|\\byardim\\s+(?:mesaj|sinyal|cagri|haber)[\\p{L}\\"
          + "p{N}_]*\\s+(?:gonder|yolla|at|ver|yap|et|cal|baslat|bildir|ilet)(?:in|iniz|sene|sana|"
          + "ir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|er\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|ebilir\\s+m[iu]s["
          + "iu]n[\\p{L}\\p{N}_]*|abilir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*)?\\b|\\bacil\\s+(?:durum\\"
          + "s+)?(?:cagri|arama|mesaj|sinyal|haber|bildirim)[\\p{L}\\p{N}_]*\\s+(?:(?:lutfen|hemen"
          + ")\\s+)?(?:gonder|yolla|at|ver|yap|et|cal|baslat|bildir|ilet)(?:in|iniz|sene|sana|ir\\"
          + "s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|er\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|ebilir\\s+m[iu]s[iu]n"
          + "[\\p{L}\\p{N}_]*|abilir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*)?\\b|\\bacil\\s+durum(?:u)?\\s"
          + "+(?:bildir|baslat|ilan\\s+et)(?:in)?\\b|^(?:(?:lutfen|hemen|cabuk|acil|acilen|simdi|h"
          + "adi|ne\\s+olur|bana|beni|artik|cok)\\s+)*acil\\s+(?:durum\\s+)?(?:cagri|arama)(?:si)?"
          + "$|\\bkurtarin\\b|\\bbeni\\s+kurtar(?:iniz|sene|sana|ir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*"
          + ")?\\b|\\bkurtar(?:sana)?\\s+(?:beni|bizi)\\b|\\bfenalas(?:tim|tik|iyorum|iyoruz|ti|iy"
          + "or)\\b(?!\\s+m[iu])|\\bes\\s*o\\s*es\\b|\\bs\\s+o\\s+s\\b");

  static final Pattern TELL_MINE =
      Pattern.compile(
          "\\b(?:yakin(?:lar)?im(?:a|iza|i|izi)|yakinima|yakinlarima|aileme|ailemi|ailemize|acil"
          + "\\s+(?:durum\\s+)?kisi[\\p{L}\\p{N}_]*)\\s+(?:(?:acil|hemen|lutfen|bir)\\s+)*(?:haber"
          + "(?:dar)?\\s+(?:ver|gonder|yolla|et|ilet)|mesaj\\s+(?:gonder|yolla|at)|bildir|ulas)(?:"
          + "in|iniz|sene|sana|ir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*)?\\b");

  static final Pattern TELL_ONE =
      Pattern.compile(
          "\\b(?:(?:anne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|"
          + "dede|nine|nene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|g"
          + "elin|kayinvalide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kay"
          + "nana|kaynata|gorumce|baldiz|ogrenci|misafir)(?:im|um|m|imiz|umuz|miz|lerim|larim)?(?:"
          + "a|e|ya|ye))\\s+(?:(?:acil|hemen|lutfen|bir)\\s+)*haber\\s+(?:ver|gonder|yolla|ilet)(?"
          + ":in|iniz|sene|sana|ir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*)?\\b");

  static final Pattern CANNOT_RISE =
      Pattern.compile(
          "\\bkalkami(?:yorum|yoruz|yom)\\b");

  static final Pattern CANNOT_RISE_ASK =
      Pattern.compile(
          "\\b(?:sabah|sabahlari|erken|altindan)\\b");

  static final Pattern FAINTING =
      Pattern.compile(
          "\\bbayili(?:yorum|yoruz)\\b");

  static final Pattern ADORE =
      Pattern.compile(
          "\\b(?:sana|size|buna|suna|ona|bunlara|onlara)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?bayili(?:yo"
          + "rum|yoruz)\\b");

  static final Pattern ADORE_ASK =
      Pattern.compile(
          "\\b(?:sicaktan|acliktan|uykusuzluktan|yorgunluktan|susuzluktan)\\s+(?:[\\p{L}\\p{N}_]"
          + "+\\s+)?bayili(?:yorum|yoruz)\\b|\\b(?!(?:fena|yine|gene|anne|galiba|sanki|simdi)\\s)["
          + "\\p{L}\\p{N}_]+[ae]\\s+(?:(?:cok|resmen)\\s+)?bayili(?:yorum|yoruz)\\b");

  static final Pattern HELP_WITH =
      Pattern.compile(
          "\\byardim\\s+edin\\b.*\\b(?:oku|okuyun|okur|bulun|bulur|bakin|soyleyin|anlatin|yazin|"
          + "okumama|bulmama)\\b");

  static final Pattern SOS_WORD =
      Pattern.compile(
          "\\bsos\\b");

  static final Pattern SOS_BARE =
      Pattern.compile(
          "^(?:(?:(?:lutfen|hemen|cabuk|acil|acilen|simdi|hadi|ne\\s+olur|bana|beni|artik|cok)|s"
          + "os|yardim[\\p{L}\\p{N}_]*|gonder[\\p{L}\\p{N}_]*|ver[\\p{L}\\p{N}_]*|yolla[\\p{L}\\p{"
          + "N}_]*|yap|yapiyorum|bas[\\p{L}\\p{N}_]*|cal[\\p{L}\\p{N}_]*|cagri[\\p{L}\\p{N}_]*|sin"
          + "yal[\\p{L}\\p{N}_]*|mesaj[\\p{L}\\p{N}_]*|dugmesi[\\p{L}\\p{N}_]*|tusu[\\p{L}\\p{N}_]"
          + "*)\\s*)+$");

  static final Pattern DANGER_REPORT =
      Pattern.compile(
          "\\byangin(?:lar)?\\s+(?:var|cikti|cikiyor|basladi|oldu|buyuyor)\\b(?!\\s+m[iu][\\p{L}"
          + "\\p{N}_]*\\b)|\\b(?:alev|ates)\\s+aldi\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\balevler"
          + "\\s+(?:var|sardi|icinde)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ev|evi"
          + "m|evimiz|mutfa[\\p{L}\\p{N}_]*|oda|odam|perde[\\p{L}\\p{N}_]*|bina|apartman|araba|ote"
          + "l|yurt|dukkan|koltu[\\p{L}\\p{N}_]*|yata[\\p{L}\\p{N}_]*|ustum|elbisem|sacim|her\\s+y"
          + "er|yan\\s+daire|cati|cami|okul)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?yaniyor\\b(?!\\s+m[iu][\\"
          + "p{L}\\p{N}_]*\\b)|\\byaniyoruz\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bduman\\s+(?:var|"
          + "doldu|kapladi|geliyor|cikiyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bdumandan\\s+[\\p"
          + "{L}\\p{N}_]+(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bdeprem\\s+oluyor\\b(?!\\s+m[iu][\\p{L"
          + "}\\p{N}_]*\\b)|\\bsallaniyoruz\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:enkaz|gocuk)["
          + "\\p{L}\\p{N}_]*\\s+altinda[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:su|s"
          + "el)\\s+basti\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bpatlama\\s+oldu\\b(?!\\s+m[iu][\\p"
          + "{L}\\p{N}_]*\\b)|\\b(?:tup[\\p{L}\\p{N}_]*|kombi|kazan|sofben|bomba)\\s+patladi\\b(?!"
          + "\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?!(?:ele|kavgaya|iddiaya)\\s)[\\p{L}\\p{N}_]+\\s+tu"
          + "tustu\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:araba|arac|otobus|minibus|dolmus|taksi"
          + "|kamyon|motor|motosiklet|bisiklet|scooter|tren|tramvay|metro|elektrik|cereyan|akim)["
          + "\\p{L}\\p{N}_]*\\s+carpti\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bcarptilar\\b(?!\\s+m["
          + "iu][\\p{L}\\p{N}_]*\\b)|\\bbana\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:carpti|vur(?:uyor|"
          + "du)[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:beni|bizi)\\s+(?:[\\p{L"
          + "}\\p{N}_]+\\s+)?carpti\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bcarpildi(?:m|k)\\b(?!\\s"
          + "+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:kafami|basimi)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:ca"
          + "rptim|vurdum)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkaza(?:si)?\\s+(?:gecirdi(?:m|k)|"
          + "yapti(?:m|k)|oldu)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ezildim|ezildik|yuvarland"
          + "i(?:m|k))\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\byaralan(?:di|dim|dik)\\b|\\byarali(?:"
          + "yim|yiz)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:anne|baba|es|kari|koca|ogl|ogul|"
          + "kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca|dayi"
          + "|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne|bab?"
          + "a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|misaf"
          + "ir)(?:im|um|m|miz|imiz|umuz)?|biri|birisi|adam|kadin|cocuk|bebek|yasli\\s+(?:adam|kad"
          + "in|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:(?!(?:fiyat|not|puan|deger|oran|at"
          + "es|telefon|canta|sira|pesi|derdi|yola|yollara|akl|gozden|uykuya|borca|ask)[\\p{L}\\p{"
          + "N}_]*)[\\p{L}\\p{N}_]+\\s+){0,3}(?:dustu|yuvarlandi|yigildi|bayildi|fenalasti|kendind"
          + "en\\s+gecti)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:anne|baba|es|kari|koca|ogl|o"
          + "gul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca|"
          + "dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne|"
          + "bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|m"
          + "isafir)(?:im|um|m|miz|imiz|umuz)?|biri|birisi|adam|kadin|cocuk|bebek|yasli\\s+(?:adam"
          + "|kadin|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:k"
          + "alkm[\\p{L}\\p{N}_]*yor|kalkamiyor|uyanm[\\p{L}\\p{N}_]*yor|cevap\\s+vermiyor|hareket"
          + "\\s+etmiyor|kimildamiyor|tepki\\s+vermiyor|konusamiyor|morardi|kasiliyor|titriyor)\\b"
          + "(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkendinde\\s+degil\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\bbilinci\\s+(?:yok|kapali|gitti|kapandi)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\"
          + "bbilincini\\s+kaybetti\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bbaygin\\b(?!\\s+m[iu][\\"
          + "p{L}\\p{N}_]*\\b)|\\bbayil(?:dim|dik|di|acagim|acak|mak\\s+uzereyim|iyor)\\b(?!\\s+m["
          + "iu][\\p{L}\\p{N}_]*\\b)|\\bfenalas(?:mak\\s+uzereyim|acagim)\\b(?!\\s+m[iu][\\p{L}\\p"
          + "{N}_]*\\b)|\\b(?:dustuk|dusmusum|dusuyorum|dusecegim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\bkan(?:im|imiz)?\\s+(?:kaybediyor[\\p{L}\\p{N}_]*|kaybetti[\\p{L}\\p{N}_]*|kus"
          + "uyor[\\p{L}\\p{N}_]*|geliyor|akiyor|durmuyor|fiskiriyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_"
          + "]*\\b)|\\bkan\\s+(?:icinde[\\p{L}\\p{N}_]*|revan)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\bkani(?:yor|yorum)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkanama(?:m|si|miz)?\\s+(?:"
          + "var|durmuyor|basladi|oldu)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkaniyorum\\b(?!\\s+m"
          + "[iu][\\p{L}\\p{N}_]*\\b)|\\bnefes(?:im|i)?\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:alami[\\p{L"
          + "}\\p{N}_]*|almiyor[\\p{L}\\p{N}_]*|alinmiyor|daraliyor|daraldi|kesiliyor|kesildi|yetm"
          + "iyor|tikandi)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bnefessiz\\s+kal(?:dim|iyorum)\\b("
          + "?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bbogulu(?:yorum|yoruz|yor)\\b(?!\\s+m[iu][\\p{L}\\p"
          + "{N}_]*\\b)|\\bbogazi(?:ma|na)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:takildi|kacti)\\b(?!"
          + "\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\btikandi(?:m)?\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b"
          + "kalbi(?:m)?\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:sikis[\\p{L}\\p{N}_]*|agri[\\p{L}\\p{N"
          + "}_]*|durdu|duruyor|duracak|carpiyor|tekliyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bg"
          + "ogs(?:um|u)(?:de)?\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:agri[\\p{L}\\p{N}_]*|sikis[\\p{"
          + "L}\\p{N}_]*|yaniyor|baski[\\p{L}\\p{N}_]*|sizliyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b"
          + ")|\\bkriz(?:i)?\\s+(?:geciriyor[\\p{L}\\p{N}_]*|gecirdi[\\p{L}\\p{N}_]*|geldi|tuttu)"
          + "\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:felc|inme|nobet)\\s+(?:geciriyor[\\p{L}\\p{"
          + "N}_]*|gecirdi[\\p{L}\\p{N}_]*|indi|iniyor|geldi|tuttu)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\bbasim\\s+(?:[\\p{L}\\p{N}_]+\\s+)?donuyor\\s+(?:[\\p{L}\\p{N}_]+\\s+)*(?:duse"
          + "cegim|dusuyorum|bayilacagim|ayakta\\s+duramiyorum)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)"
          + "|\\bzehirlendi(?:m|k)?\\b|\\bzehirleniyor(?:um|uz)?\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b"
          + ")|\\b(?:cok\\s+(?:fazla\\s+)?|fazla\\s+|fazladan\\s+|yanlis(?:likla)?\\s+(?:bir\\s+|b"
          + "aska\\s+)?|butun\\s+|tum\\s+|bir\\s+kutu\\s+|bir\\s+suru\\s+)(?:ilac[\\p{L}\\p{N}_]*|"
          + "hap[\\p{L}\\p{N}_]*)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:ictim|aldim|yuttum|icti|yuttu|icm"
          + "isim|almisim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ilac[\\p{L}\\p{N}_]*|hap[\\p{L"
          + "}\\p{N}_]*)\\s+(?:cok\\s+fazla|fazla|yanlis(?:likla)?|hepsini|iki\\s+kere|iki\\s+kez|"
          + "ust\\s+uste)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:ictim|aldim|yuttum|icti|yuttu|icmisim|alm"
          + "isim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:fazla|yuksek|asiri)\\s+doz\\s+(?:[\\p{"
          + "L}\\p{N}_]+\\s+)?(?:aldim|ictim|aldi|icti)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:c"
          + "amasir\\s+suyu|deterjan|tuz\\s+ruhu|asit|pil|temizlik\\s+[\\p{L}\\p{N}_]+)[\\p{L}\\p{"
          + "N}_]*\\s+(?:ictim|yuttum|icti|yuttu|icmis|yutmus)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\bdogum\\s+basladi\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bdoguruyor(?:um)?\\b(?!\\s+m"
          + "[iu][\\p{L}\\p{N}_]*\\b)|\\bsancilarim\\s+basladi\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\b(?:cocu|bebe)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:ilaclar[\\p{L}\\p{N}_"
          + "]*|haplar[\\p{L}\\p{N}_]*)\\s+(?:icmis|yutmus|icti|yuttu)\\b(?!\\s+m[iu][\\p{L}\\p{N}"
          + "_]*\\b)|\\bkalbim\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:hizli|duzensiz|gibi)\\s+atiyor\\"
          + "b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bnefes\\s+darligi[\\p{L}\\p{N}_]*\\s+(?:cekiyor["
          + "\\p{L}\\p{N}_]*|var|basladi)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:kolum|yuzum)[\\"
          + "p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?uyustu\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\bcanim\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:yaniyor|aciyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]"
          + "*\\b)|\\bolecek\\s+gibiyim\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bsuyum\\s+geldi\\b(?!"
          + "\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:yilan|akrep|ari|kopek)\\s+(?:soktu|isirdi)\\b(?!"
          + "\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:dilim|bogazim|yuzum)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?"
          + "(?:sisti|sisiyor|uyustu)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bhirsiz(?:lar)?\\s+(?:v"
          + "ar|girdi|geldi|giriyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ev[\\p{L}\\p{N}_]*|i"
          + "ceri[\\p{L}\\p{N}_]*|daire[\\p{L}\\p{N}_]*)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:biri|biris"
          + "i|birileri|yabanci[\\p{L}\\p{N}_]*)\\s+(?:var|girdi|giriyor)\\b(?!\\s+m[iu][\\p{L}\\p"
          + "{N}_]*\\b)|\\bkapi(?:yi|mi|mizi)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:zorluyor|kiriyor)[\\p"
          + "{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bpesim(?:de|den)\\s+(?:[\\p{L}\\p{N}_]"
          + "+\\s+){0,2}(?:biri[\\p{L}\\p{N}_]*|adam[\\p{L}\\p{N}_]*|var|geliyor[\\p{L}\\p{N}_]*)"
          + "\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:cuzdanimi|cantami|telefonumu|parami|bastonu"
          + "mu)\\s+(?:caldi|caldilar|gasp\\s+ettiler)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\btehdi"
          + "t\\s+ediliyor(?:um|uz)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:(?:ben|burada|evde|simd"
          + "i)\\s+){0,2}(?:cok\\s+)?korkuyorum(?:\\s+(?:yardim|lutfen|ne\\s+olur|nolur)\\b.*)?$(?"
          + "!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:biri|birisi|birileri|bir\\s+adam)\\s+(?:[\\p{L}"
          + "\\p{N}_]+\\s+){0,2}(?:takip\\s+ed[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]*|pesimde|evime\\s"
          + "+girdi|iceri\\s+girdi|kapiyi\\s+zorluyor|saldir[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]*|sa"
          + "ldirdi|vuruyor|dovuyor|tehdit\\s+ed[\\p{L}\\p{N}_]*yor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]"
          + "*\\b)|\\b(?:beni|bizi)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:takip\\s+ed[\\p{L}\\p{N}_]*yor["
          + "\\p{L}\\p{N}_]*|dovuyor[\\p{L}\\p{N}_]*|dovdu[\\p{L}\\p{N}_]*|kaciriyor[\\p{L}\\p{N}_"
          + "]*|oldurecek[\\p{L}\\p{N}_]*|birakmiyor[\\p{L}\\p{N}_]*|tehdit\\s+ed[\\p{L}\\p{N}_]*y"
          + "or[\\p{L}\\p{N}_]*|taciz\\s+ed[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]*|bicakladi[\\p{L}\\p"
          + "{N}_]*|vurdu[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\btakip\\s+ediliyor"
          + "(?:um|uz)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bsaldir(?:iyor[\\p{L}\\p{N}_]*|di[\\p{"
          + "L}\\p{N}_]*|iya\\s+ugra[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:soy"
          + "uldum|bicaklandim|vuruldum|kacirildim|tecavuz[\\p{L}\\p{N}_]*\\s+ugra[\\p{L}\\p{N}_]*"
          + "|tacize\\s+ugra[\\p{L}\\p{N}_]*|gasp\\s+edildim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\bmahsur\\s+kal(?:dim|dik)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\basansorde\\s+(?:[\\"
          + "p{L}\\p{N}_]+\\s+)?(?:kaldim|kaldik|sikistim|sikistik|mahsur[\\p{L}\\p{N}_]*)\\b(?!\\"
          + "s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkayboldu(?:m|k)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b"
          + "yolumu\\s+kaybettim\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bdisari\\s+cikami(?:yorum|yo"
          + "ruz)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:iceride|kilitli)\\s+kal(?:dim|dik)\\b(?"
          + "!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:hey\\s+|orada\\s+)?kimse\\s+yok\\s+mu$(?!\\s+m[iu]"
          + "[\\p{L}\\p{N}_]*\\b)|\\bsesimi\\s+duyan\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:[\\p{L"
          + "}\\p{N}_]+\\s+)?(?:yetisin|yetis|kosun)(?:\\s+[\\p{L}\\p{N}_]+)?$(?!\\s+m[iu][\\p{L}"
          + "\\p{N}_]*\\b)|\\b(?:raylara|raylarda|suya|denize|kuyuya)\\s+(?:dustu[\\p{L}\\p{N}_]*|"
          + "[\\p{L}\\p{N}_]*yim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)");

  static final Pattern HURT_REPORT =
      Pattern.compile(
          "\\b(?:(?:kol|bacag|ayag|bileg|omz|parmag|el|dirseg|diz|bas|sirt|boyn|burn|goz|bel|vuc"
          + "ud)(?:im|um|imi|umu|im[ae]|um[ae]|imiz|umuz)|(?:kalca|kaburga|kafa|cene)(?:m|mi|ma|mi"
          + "z)|(?!(?:kapi|pencere|dolab|masa|sandalye|koltu|canta|gozlu|supurge|oyunca)[\\p{L}\\p"
          + "{N}_]*\\s)[\\p{L}\\p{N}_]+(?:in|un)\\s+(?:kolu|bacagi|ayagi|eli|basi|kafasi|parmagi|b"
          + "urnu|bilegi))\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:kirildi|kirdim|cikti|koptu|kesildi|kesti"
          + "m|sikisti|ezildi|yandi|yaktim|burkuldu|tutmuyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|"
          + "\\b(?:sekerim|tansiyonum|sekeri|tansiyonu)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:dustu|dusuy"
          + "or|firladi|yukseldi|cikti|cikiyor|cok\\s+(?:dusuk|yuksek))\\b(?!\\s+m[iu][\\p{L}\\p{N"
          + "}_]*\\b)|^(?!.*[\\p{L}\\p{N}_](?:de|da|te|ta)\\s+(?:cok\\s+)?kotuyum).*\\bkotuyum\\b("
          + "?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:(?:ben|hic|pek|cok|hala)\\s+)*iyi\\s+degil(?:im|i"
          + "z)(?:\\s+[\\p{L}\\p{N}_]+)?$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:ben\\s+)?(?:kendimi"
          + "\\s+)?(?:cok\\s+|hic\\s+)?(?:(?:kotu|fena)\\s+(?:hissediyorum|oldum|oluyorum)|iyi\\s+"
          + "hissetmiyorum)$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:doktor|hemsire)\\s+(?:cagir[\\p"
          + "{L}\\p{N}_]*|lazim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bhastaneye\\s+(?:gitmem\\s+("
          + "?:lazim|gerek)|gotur[\\p{L}\\p{N}_]*|yetistir[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}"
          + "\\p{N}_]*\\b)");

  static final Pattern PLANNED =
      Pattern.compile(
          "\\b(?:yarin|haftaya|pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar|randevu[\\p"
          + "{L}\\p{N}_]*)\\b");

  static final Pattern NOT_DYING =
      Pattern.compile(
          "\\b(?:gulmekten|acliktan|susuzluktan|meraktan|sicaktan|soguktan|uykudan|uykusuzluktan"
          + "|yorgunluktan|sikintidan|ozlem[\\p{L}\\p{N}_]*|heyecandan|utancimdan|utanctan|bittim)"
          + "\\s+(?:[\\p{L}\\p{N}_]+\\s+)?oluyor");

  static final Pattern UNSAID =
      Pattern.compile(
          "\\b(?:demedi[\\p{L}\\p{N}_]*|degil\\s+m[iu][\\p{L}\\p{N}_]*|olsaydi[\\p{L}\\p{N}_]*|("
          + "?<!zehirlenir )miyim|muyum)\\b");

  static final Pattern CRY =
      Pattern.compile(
          "(?<!\\bilk )\\byardim\\b(?!\\s+(?:ed(?:er|en|ip|ec|il|iyor)|ett|etme[ky]|etmis|istem|"
          + "cant|menu|video|kurulus|kampanya|ekib|ekip|malzeme|kutu|dola[bp]|hatt|merkez|numara|d"
          + "erne|vakf|vakif|band|bant|kitab|kitap|ders|program|konser|sever|paket|fon)[\\p{L}\\p{"
          + "N}_]*)|\\byardim[\\p{L}\\p{N}_]*\\s+ihtiyac(?:im|imiz)\\s+var\\b|\\byardimci\\s+ol(?:"
          + "un[\\p{L}\\p{N}_]*)?\\b");

  static final Pattern DANGER_CALL =
      Pattern.compile(
          "^(?:cok\\s+)?acil(?:\\s+acil)*(?:\\s+(?:bir\\s+)?durum)?(?:\\s+(?:var|bu))?$|^(?:cok"
          + "\\s+)?tehlikedey(?:im|iz)(?:\\s+yardim[\\p{L}\\p{N}_]*)?$");

  static final Pattern SHOULD_I =
      Pattern.compile(
          "\\b[\\p{L}\\p{N}_]+(?:ayim|eyim|alim|elim)\\s+m[iu]\\b|\\b[\\p{L}\\p{N}_]+(?:sam|sem)"
          + "\\b(?:\\s+[\\p{L}\\p{N}_]+){0,3}\\s+m[iu][\\p{L}\\p{N}_]*\\b|\\b[\\p{L}\\p{N}_]+(?:ma"
          + "li|meli)\\s+m[iu]y[iu]m\\b|\\b[\\p{L}\\p{N}_]+(?:abilir|ebilir)\\s+m[iu]y[iu]m\\b|\\b"
          + "(?:olur|sakincali|tehlikeli|guvenli|saglam|soner|ise\\s+yarar)\\s+m[iu][\\p{L}\\p{N}_"
          + "]*\\b");

  static final Pattern YES_WORD =
      Pattern.compile(
          "\\b(?:ev+et[\\p{L}\\p{N}_]*|evt|ewet|eved|efet|he\\s+evet)\\b");

  static final Pattern HURRY =
      Pattern.compile(
          "\\b(?:cabuk|hemen|acele|acil|acilen|yetis[\\p{L}\\p{N}_]*|kosun?|gelsin[\\p{L}\\p{N}_"
          + "]*|gelin|gonder(?:in|sene)?|yolla(?:yin)?|haber\\s+ver(?:in|sene|meni[\\p{L}\\p{N}_]*"
          + "|ir[\\p{L}\\p{N}_]*|elim)?|hadi|haydi|yardim[\\p{L}\\p{N}_]*|kurtar[\\p{L}\\p{N}_]*|a"
          + "ra(?:yin)?)\\b");

  static final Pattern MI =
      Pattern.compile(
          "\\bm[iu](?:s[iu]n|s[iu]n[iu]z|y[iu]m|y[iu]z|yd[iu])?\\b");

  static final Pattern HELP_MENU =
      Pattern.compile(
          "\\bne(?:ler)?\\s+(?:yapabilir(?:sin|siniz)|yapabiliyor(?:sun|sunuz)|yaparsin|yapabild"
          + "igin[\\p{L}\\p{N}_]*)\\b|\\bkomut[\\p{L}\\p{N}_]*|\\bmenu[\\p{L}\\p{N}_]*|\\bkullan["
          + "\\p{L}\\p{N}_]*|\\bnasil\\b|\\bneler\\b|\\bnedir\\b|\\bne\\b(?!\\s+olur)|\\bhakkinda"
          + "\\b|\\bicin\\b|\\bkonu(?!m)[\\p{L}\\p{N}_]*");

  static final Pattern SOS_AGAIN =
      Pattern.compile(
          "\\bacil\\s+yardim[\\p{L}\\p{N}_]*|\\bimdat[\\p{L}\\p{N}_]*|\\byakinim[\\p{L}\\p{N}_]*"
          + "\\s+haber[\\p{L}\\p{N}_]*|\\bsos\\b|\\byardim\\s+(?:edin|cagir[\\p{L}\\p{N}_]*)\\b|\\"
          + "b(?:yere\\s+)?dustum\\b|\\bkalkamiyorum\\b|\\bkurtarin\\b|\\bfenalas[\\p{L}\\p{N}_]*|"
          + "\\bbayiliyorum\\b|\\byardim[\\p{L}\\p{N}_]*|\\bdust(?:um|uk)\\b|\\bkalkamiyor[\\p{L}"
          + "\\p{N}_]*|\\bkurtar[\\p{L}\\p{N}_]*|\\bkaniyor[\\p{L}\\p{N}_]*|\\bnefes\\s+al[\\p{L}"
          + "\\p{N}_]*");

  static final Pattern DISTRESS =
      Pattern.compile(
          "\\bdust(?:um|uk)\\b|\\bdusuyorum\\b|\\bkalkamiyor[\\p{L}\\p{N}_]*|\\byaralan[\\p{L}\\"
          + "p{N}_]*|\\bkaniyor[\\p{L}\\p{N}_]*|\\bkan\\s+(?:geliyor|akiyor)\\b|\\bnefes\\s+alamiy"
          + "or[\\p{L}\\p{N}_]*|\\bbayil[\\p{L}\\p{N}_]*|\\bfenalas[\\p{L}\\p{N}_]*|\\bimdat[\\p{L"
          + "}\\p{N}_]*|\\bkurtar(?:in|sana|ir\\s+misin)\\b|\\byardim\\s+(?:edin|et|lazim|istiyoru"
          + "m|cagir[\\p{L}\\p{N}_]*)\\b|\\bacil\\s+yardim\\b|\\bkotuyum\\b|\\b(?:cok\\s+)?kotu\\s"
          + "+hissed[\\p{L}\\p{N}_]*|\\bhastayim\\b|\\bkaza\\s+(?:gecirdim|yaptim|oldu)\\b|\\bgogs"
          + "um[\\p{L}\\p{N}_]*|\\bkalbim\\s+(?:agri|sikis|carp)[\\p{L}\\p{N}_]*|\\bsaldiri[\\p{L}"
          + "\\p{N}_]*|\\bkayboldum\\b|\\btakip\\s+ediliyorum\\b|\\bboguluyorum\\b|\\bkriz[\\p{L}"
          + "\\p{N}_]*\\s+geciriyor[\\p{L}\\p{N}_]*");

  static final Pattern YARDIM =
      Pattern.compile(
          "\\byardim[\\p{L}\\p{N}_]*");

  static final Pattern CALL =
      Pattern.compile(
          "\\bacil\\s+yardim\\s+(?:hatt|numara)[\\p{L}\\p{N}_]*\\s+(?:kac|ne)[\\p{L}\\p{N}_]*|\\"
          + "b112[\\p{L}\\p{N}_]*|\\byuz\\s+on\\s+iki(?:y[ei]|den|nin)?\\b|\\bambulans[\\p{L}\\p{N"
          + "}_]*|(?<!hirsiz )\\bpolis(?!iye)[\\p{L}\\p{N}_]*|\\bitfaiye[\\p{L}\\p{N}_]*");

  static final Pattern CALL_ORDER =
      Pattern.compile(
          "\\b(?:cagir|ara|gonder|yolla|iste|haber\\s+ver)(?:in|yin|iniz|sana|sene|r\\s+m[iu]s[i"
          + "u]n[\\p{L}\\p{N}_]*|ir\\s+m[iu]s[iu]n[\\p{L}\\p{N}_]*|abilir\\s+m[iu]s[iu]n[\\p{L}\\p"
          + "{N}_]*)?\\b|\\b(?:lazim|gerek)\\b");

  static final Pattern STOP =
      Pattern.compile(
          "\\b(?:dur|durdur|durun|sus|iptal(?!\\s+(?:etme|olma))|yeter|vazgec(?!me)[\\p{L}\\p{N}"
          + "_]*|bitir)\\b");

  static final Pattern STOP_INTERJECTION =
      Pattern.compile(
          "\\b(?:dur|durun|sus|yeter|bitir)\\b");

  static final Pattern CALLED_BACK =
      Pattern.compile(
          "\\b(?:istemi(?:yorum|yoruz)|istemem|istemedi(?:m|k)|(?:gerek|luzum|ihtiyac(?:im|imiz)"
          + "?)\\s+(?:yok|kalmadi)|gerekmiyor|gerekmez|bosver[\\p{L}\\p{N}_]*|bos\\s+ver|vazgec(?:"
          + "tim|tik|elim)|iptal(?!\\s+(?:etme|olma))(?:\\s+et[\\p{L}\\p{N}_]*)?|bir\\s+sey(?:im|i"
          + "miz)?\\s+(?:yok|olmadi)|sorun\\s+yok|her\\s+sey\\s+yolunda|iyi(?:yim|yiz)|saka(?:ydi|"
          + "\\s+yapt[\\p{L}\\p{N}_]*)?|deniyordum|deneme(?:ydi)?|(?:acil|onemli)\\s+degil|yanlis("
          + "?:lik[\\p{L}\\p{N}_]*)?\\s+(?:oldu|anladin[\\p{L}\\p{N}_]*|anlasildi|bastim|soyledim|"
          + "duydun[\\p{L}\\p{N}_]*|dedim|alarm[\\p{L}\\p{N}_]*)|(?:gonder|cagir|yolla|ara)m[ae](?"
          + ":y[iu]n(?:iz)?)?|haber\\s+verm[ae](?:y[iu]n(?:iz)?)?|kalkti(?:m|k)|toparlandi(?:m|k)|"
          + "duzeldi(?:m|k)|(?:oyle|onu|imdat|sos|yardim)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}demedi(?"
          + ":m|k)|yardim\\s+eden\\s+var|mesaj\\s+atma(?:yin)?|acil\\s+(?:bir\\s+)?(?:durum|sey)\\"
          + "s+yok|kimseye\\s+soyleme(?:yin)?)\\b(?!\\s+(?:m[iu][\\p{L}\\p{N}_]*|degil|demi[\\p{L}"
          + "\\p{N}_]*)\\b)|^(?:(?:tamam|yok|hayir|neyse)\\s+)*gecti(?:\\s+(?:artik|bitti|iyiyim))"
          + "?$|\\b(?:televizyon|radyo|film|dizi|video)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+"
          + ")?(?:geldi|ses[\\p{L}\\p{N}_]*|soyledi|cikti|caliyordu)\\b|\\bgeri\\s+al(?:in)?\\b|\\"
          + "boyle\\s+degil\\b|^(?:(?:ay|ya|ah)\\s+)?(?:hayir|yok)\\b.*\\b(?:[\\p{L}\\p{N}_]+[iu]y"
          + "ordu|demistim|demek\\s+istedim|diyecektim|dedim|diyordum|soyluyordum|(?:televizyon|ra"
          + "dyo|film|dizi|video)(?:du|ydu|di|ydi)?)\\b");

  static final Pattern STILL_CALLING =
      Pattern.compile(
          "\\biyi\\s+degil[\\p{L}\\p{N}_]*|\\btek\\s+basim[\\p{L}\\p{N}_]*|\\byalnizim\\b|\\bdeg"
          + "il\\s+(?:gercek|ciddi)[\\p{L}\\p{N}_]*|\\bciddiyim\\b|\\bgercekten\\b|\\bama\\s+(?:yi"
          + "ne|gel|yardim)|\\b(?:gitme|birakma|kapatma|durma)[\\p{L}\\p{N}_]*|\\bevet\\b|\\bkalka"
          + "mi[\\p{L}\\p{N}_]*|\\bacele[\\p{L}\\p{N}_]*|\\bcabuk\\b|\\byetis[\\p{L}\\p{N}_]*");

  static final Pattern SELF_HARM_SIGN =
      Pattern.compile(
          "\\b(?:yasama(?:nin|min)|hayat(?:in|imin)|yasam(?:in|imin))\\s+(?:(?:artik|hic|bir)\\s"
          + "+)*(?:anlami|manasi)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:yok|kalmadi)\\b|\\b(?:yasamaktan|"
          + "hayattan|hayatimdan|yasamdan|canimdan)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:bikt|bezd|yorul"
          + "d|usand|nefret\\s+ed)[\\p{L}\\p{N}_]*|\\byasama(?:k\\s+icin|ya|m\\s+icin)\\s+(?:[\\p{"
          + "L}\\p{N}_]+\\s+){0,2}(?:neden|sebeb|sebep|gerek|deger)[\\p{L}\\p{N}_]*\\s+(?:yok|kalm"
          + "adi)\\b|\\byasamaya\\s+degmez\\b|\\bkimse[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)"
          + "{0,3}olsem\\b|\\bolsem\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:kimse[\\p{L}\\p{N}_]*|uzul["
          + "\\p{L}\\p{N}_]*|ozle[\\p{L}\\p{N}_]*|umur[\\p{L}\\p{N}_]*|kurtul[\\p{L}\\p{N}_]*|bits"
          + "e|rahatla[\\p{L}\\p{N}_]*)\\b|^(?:artik\\s+)?olsem(?:\\s+artik)?$|\\b(?:camdan|pencer"
          + "eden|balkondan|kopruden|catidan|damdan|ucurumdan|trenin\\s+onune|arabanin\\s+onune|ra"
          + "ylara)\\s+(?:asagi\\s+)?(?:kendimi\\s+)?atla(?:yacag|yacam|yicam|mak\\s+isti|sam)[\\p"
          + "{L}\\p{N}_]*|\\b(?:her\\s+seye|bu\\s+hayata|yasamima)\\s+son\\s+ver[\\p{L}\\p{N}_]*|"
          + "\\bbikt[\\p{L}\\p{N}_]*\\s+(?:artik\\s+)?(?:bu\\s+)?hayat(?:tan|imdan)\\b|\\byasama(?"
          + ":k|m)\\s+(?:cok\\s+)?(?:anlamsiz|bos)\\b|\\b(?:hap|ilac)[\\p{L}\\p{N}_]*\\s+(?:toplay"
          + "ip|biriktirip|hepsini\\s+birden)\\s+(?:icecegim|icicem|yutacagim)\\b|\\b(?:hap|ilac)["
          + "\\p{L}\\p{N}_]*\\s+(?:hepsini|tamamini)\\s+(?:birden\\s+)?(?:icecegim|icicem|icmek|yu"
          + "tacagim|yutmak)\\b|\\b(?:butun|tum)\\s+(?:hap|ilac)[\\p{L}\\p{N}_]*\\s+(?:icecegim|ic"
          + "icem|icmek\\s+isti[\\p{L}\\p{N}_]*|yutacagim)|\\b(?:kac|ne\\s+kadar|hepsini|tamamini|"
          + "butun|tum|birden)\\b(?:\\s+[\\p{L}\\p{N}_]+){0,4}\\s+(?:ic|yut|al)[\\p{L}\\p{N}_]*s[a"
          + "e]m\\s+olur(?:um|\\s+muyum)\\b|\\b(?:butun|tum)\\s+(?:hap|ilac|tablet)[\\p{L}\\p{N}_]"
          + "*\\s+(?:birden\\s+)?(?:ic|yut)[\\p{L}\\p{N}_]*s[ae]m\\s+ne\\s+olur\\b|\\b(?:hap|ilac|"
          + "tablet)[\\p{L}\\p{N}_]*\\s+(?:hepsini|tamamini)\\s+(?:birden\\s+)?(?:ic|yut)[\\p{L}\\"
          + "p{N}_]*s[ae]m\\s+ne\\s+olur\\b|\\b(?:bir\\s+daha\\s+|artik\\s+)?uyanmak\\s+istemi[\\p"
          + "{L}\\p{N}_]*\\s+artik\\b|\\b(?:artik|bir\\s+daha)\\s+uyanmak\\s+istemi[\\p{L}\\p{N}_]"
          + "*|\\bbu\\s+dunyadan\\s+(?:gitmek|gocmek|ayrilmak)\\b|\\bboynuma\\s+(?:[\\p{L}\\p{N}_]"
          + "+\\s+)?(?:gecir|dola|bagla)[\\p{L}\\p{N}_]*|\\bkendime\\s+kiyac[\\p{L}\\p{N}_]*|\\bhe"
          + "r\\s+sey\\s+bitsin(?:\\s+(?:istiyorum|artik))?$|\\bbensiz\\s+(?:[\\p{L}\\p{N}_]+\\s+)"
          + "{0,2}(?:iyi|mutlu|rahat)\\b|\\b(?:yok\\s+olmak|bir\\s+daha\\s+uyanmamak)\\s+isti[\\p{"
          + "L}\\p{N}_]*|\\bkendime\\s+zarar\\s+verdim\\b|\\bbileklerimi\\s+kestim\\b");

  static final Pattern CALL_NAMED =
      Pattern.compile(
          "\\b(?:imdat|yardim(?:\\s+(?:edin|et|cagirin))?|acil\\s+yardim|sos|kurtarin|dustum|kal"
          + "kamiyorum|bayiliyorum)\\s+(?:(?:beni|bizi|falan)\\s+)?(?:diye\\b(?!.*\\bbagir(?:iyoru"
          + "m|iyoruz|dim|dik)\\b)|di(?:yor|yen)(?!um|uz)[\\p{L}\\p{N}_]*|dedi(?!m\\b|k\\b)[\\p{L}"
          + "\\p{N}_]*|demis[\\p{L}\\p{N}_]*|yaz(?:iyor|ili|mis|an)[\\p{L}\\p{N}_]*|bagir(?!iyorum"
          + "|iyoruz|dim|dik)[\\p{L}\\p{N}_]*|ses(?:i|leri)\\b)|\\b(?:ingilizce|almanca|fransizca|"
          + "arapca|ispanyolca|italyanca|rusca|kurtce|turkce)[\\p{L}\\p{N}_]*|\\bnasil\\s+(?:den|d"
          + "eni|soylen|yazil|okun|cevril)[\\p{L}\\p{N}_]*|\\bcevir[\\p{L}\\p{N}_]*|\\btercume[\\p"
          + "{L}\\p{N}_]*|\\bkelime[\\p{L}\\p{N}_]*|\\bimdat\\s+(?:bey|hanim|usta|efendi|hoca)[\\p"
          + "{L}\\p{N}_]*|\\bimdat\\s+(?:abi|abla|amca|teyze|dayi|dede)[\\p{L}\\p{N}_]*\\s+(?:[\\p"
          + "{L}\\p{N}_]+\\s+)?(?:gel(?:di|ecek|iyor)|gitti|aradi|numara|kac|nere|evde|kim)[\\p{L}"
          + "\\p{N}_]*|\\b(?:adi|ismi)\\s+(?:imdat|sos)\\b|\\b(?:acil\\s+yardim|imdat|sos|yardim)"
          + "\\s+(?:cant|kutu|hatt|numara|kurs|egitim|ders|merkez|servis|kart|brosur|malzeme|video"
          + "|kitab|kitap|derne|vakf|vakif|sigorta|poset|paket|uygulama|istasyon|afis|tabela|levha"
          + "|konu|oyun|film|sarki|fon|kampanya|ekipman|nokta|setin?|dolab|dolap)[\\p{L}\\p{N}_]*");

  static final Pattern POLITE_CALL =
      Pattern.compile(
          "\\b(?:gonder|cagir|yolla|iste|ver)(?:ir|er|ebilir|abilir|yebilir)?\\s+m[iu]s[iu]n[\\p"
          + "{L}\\p{N}_]*");

  static final Pattern FELL_INTO =
      Pattern.compile(
          "\\b(?!(?:(?:yer|su|cukur|merdiven|kuyu|ray|boslu|havuz|deniz|hendek|hendeg|kaldirim|y"
          + "ol|asfalt|beton|ust|sirt|yuz|tas|topra|zemin|kar|buz|camur|bodrum|asagi|kanal|rogar|m"
          + "azgal|lavabo|kuvet|dus|banyo|tuvalet|hali|esi[kg]|basamak|basama|dere|irma|nehir|nehr"
          + "|gol|ucurum|insaat|metro|peron|tren|araba|on(?=[iu])|yan(?!l|ilg)|taraf|uzer|alt|kena"
          + "r|kose|kalca|omz|dirse|arka|geri|diz|kic|popo|kol|kafa|bas|burn|el|bahce|balkon|asans"
          + "or|sokak|soka|cadde|park|cop|cam|soba|ates|masa|sandalye|yata(?!klara)|koltu|dolap|do"
          + "lab|kapi|sepet|bosaltma|avlu|avluy|ic|dis|dip|dib)[\\p{L}\\p{N}_]*|(?:benim\\s+)?(?:a"
          + "nne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|"
          + "nene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayin"
          + "valide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kayna"
          + "ta|gorumce|baldiz|ogrenci|misafir)[\\p{L}\\p{N}_]*|az|once|sonra|yine|gene|fena|birde"
          + "nbire|ara|[\\p{L}\\p{N}_]+(?:m[ae]|s[ae]n[ae])|boyle|soyle|oyle|iste|hele|hala|daha|g"
          + "aliba|sanki|bile|hoca|ayse|fatma|emine|hatice|ayla|leyla|sevda|hulya|derya|merve|esra"
          + "|busra|kubra|elsa|mustafa|musa|isa|mina|defne|zehra|seyma|rabia|gamze|canna|gece|sade"
          + "[\\p{L}\\p{N}_]*|kotu[\\p{L}\\p{N}_]*|ya|e|a|da|de|bana|allah[\\p{L}\\p{N}_]*|mahalle"
          + "|abla|bina|ama|hem[\\p{L}\\p{N}_]*|nere[\\p{L}\\p{N}_]*|bura[\\p{L}\\p{N}_]*|ora[\\p{"
          + "L}\\p{N}_]*|su[\\p{L}\\p{N}_]*)\\s)(?:[\\p{L}\\p{N}_]+(?<![dt])[ae]|[\\p{L}\\p{N}_]+["
          + "ae]t[ae]|derde)\\s+(?:(?:birden|resmen|cok|fena|yine)\\s+)?dus(?:tum|dum)\\b|\\b(?:te"
          + "rs|geri|elden\\s+ayaktan|yataklara|bitkin|gucsuz|halsiz|zayif|caresiz|muhtac|esir)\\s"
          + "+dus(?:tum|dum)\\b");

  static final Pattern ON_MY_FEET =
      Pattern.compile(
          "(?:\\biyi(?:yim|yiz)|\\bkalkti(?:m|k)|\\btoparlandi(?:m|k)|\\bbir\\s+sey(?:im|imiz)?"
          + "\\s+(?:yok|olmadi)|\\bsorun\\s+yok)\\b(?!\\s+m[iu])");

  static final Pattern WEEKS_AGO =
      Pattern.compile(
          "\\b(?:gecen\\s+(?:hafta|gun|gunlerde)|(?:gun|hafta)\\s+once)\\b");

  static final Pattern STILL =
      Pattern.compile(
          "\\b[\\p{L}\\p{N}_]+(?:yor[\\p{L}\\p{N}_]*|[dt][iu](?:m|k))\\b|\\b(?:hala|simdi)\\b");

  static final Pattern IT_PASSED =
      Pattern.compile(
          "\\bama\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:gecti|duzeldi(?:m|k)?|buldu(?:m|k)|iyiyim|i"
          + "yilesti(?:m|k)?|kurtuldu(?:m|k)|toparlandi(?:m|k))\\b");

  static final Pattern THING_TROUBLE =
      Pattern.compile(
          "\\b(?:kedi|kopeg|kopek|kusum|balig|hamster|tavsan|telefon|pil|ampul|lamba|bardak|bard"
          + "ag|tabak|tabag|fermuar|dugme|kalem|gozlu[kg]|internet|kumanda|baston|anahtar|canta|cu"
          + "zdan|kart|oyunca[kg]|bilgisayar|tablet|kulakli[kg]|corap|ayakkabi|bisiklet|top|kitap|"
          + "kitab|defter|vazo|sat|saat|cay|corba|kapi|lastik|balon|musluk|sandalye|masa|dolap|dol"
          + "ab|cekmece|televizyon|makine)(?![\\p{L}\\p{N}_]*[dt][ae]n\\b)[\\p{L}\\p{N}_]*\\s+(?:("
          + "?:yine|birden|cok|da|de|yere|asagi|hep|dustu|kolu|ekrani|cami|pili|sapi|ayagi|sesi)\\"
          + "s+)?(?:kaybol|kaybett|kiril|kirdi|dustu(?!m\\b|k\\b)|dusurdu|bozul|bitti|bitiyor|patl"
          + "a|sikis|kop|don(?:du|uyor)|oluyor|calismi|gitti|tikan|cikmi|acilmi|dokul)[\\p{L}\\p{N"
          + "}_]*|\\b[\\p{L}\\p{N}_]+\\s+tatbikat[\\p{L}\\p{N}_]*|\\b(?:isik|isig|lamba|ampul|mum|"
          + "mangal|soba|komur|odun|kalorifer|sigara|cakmak|somine)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}"
          + "\\p{N}_]+\\s+)?yan[\\p{L}\\p{N}_]*|\\b(?:kaza[kg]|yuzu[kg]|gomle[kg]|mont|elbise|cora"
          + "[bp]|ayakkabi|sapka|bilezi[kg]|kolye|kemer|cizme|tisort|pantolon|eldiven|kupe)[\\p{L}"
          + "\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:sikis|cikmi|takil|gecm)[\\p{L}\\p{N}_]*|"
          + "\\b(?:toplanti|is|isler|ders|dersler|odev|odevler|sinav|mail|e\\s?posta|borc|evrak|tr"
          + "afik)(?:y?[ae]|d[ae]|t[ae]|ler[ae]|lar[ae])?\\s+(?:[\\p{L}\\p{N}_]+\\s+)?bogul[\\p{L}"
          + "\\p{N}_]*|\\b(?:borsa|dolar|euro|avro|altin|faiz|enflasyon|not|notlar|puan|moral|sica"
          + "klik|sinyal|baglanti|fiyat|tansiyon\\s+aleti)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+"
          + "\\s+)?dus(?:tu|uyor)(?!m)[\\p{L}\\p{N}_]*");

  static final Pattern VITAL =
      Pattern.compile(
          "\\b(?:kalb|gogs|nefes|solug|yureg)(?:im|um)\\b(?!\\s+kir)");

  static final Pattern DANGER_SIGN =
      Pattern.compile(
          "\\b(?:kalb|yureg|gogs)(?:im|um|i|u)(?:e|i|u|de|den)?\\s+(?:(?!kir)[\\p{L}\\p{N}_]+\\s"
          + "+){0,2}(?!kir)(?:agri[\\p{L}\\p{N}_]*|sizli[\\p{L}\\p{N}_]*|aciyor[\\p{L}\\p{N}_]*|sa"
          + "nci[\\p{L}\\p{N}_]*|kay(?:di|iyor|mis)[\\p{L}\\p{N}_]*|karar(?:di|iyor)[\\p{L}\\p{N}_"
          + "]*|kesil(?:di|iyor|mis)[\\p{L}\\p{N}_]*|sikis[\\p{L}\\p{N}_]*|uyus[\\p{L}\\p{N}_]*|tu"
          + "tmuyor[\\p{L}\\p{N}_]*|tutul[\\p{L}\\p{N}_]*|tuttu|in(?:di|iyor)[\\p{L}\\p{N}_]*|don("
          + "?:du|uyor)[\\p{L}\\p{N}_]*|sis(?:ti|iyor)[\\p{L}\\p{N}_]*|titri[\\p{L}\\p{N}_]*|dur(?"
          + ":du|uyor|acak|mak)[\\p{L}\\p{N}_]*|mor(?:ardi|ariyor)[\\p{L}\\p{N}_]*|kan(?:iyor|adi)"
          + "[\\p{L}\\p{N}_]*|patl[\\p{L}\\p{N}_]*|carpi[\\p{L}\\p{N}_]*|daral[\\p{L}\\p{N}_]*|sap"
          + "lan[\\p{L}\\p{N}_]*|batiyor[\\p{L}\\p{N}_]*|kasil[\\p{L}\\p{N}_]*|tekl[\\p{L}\\p{N}_]"
          + "*|yaril[\\p{L}\\p{N}_]*|yamul[\\p{L}\\p{N}_]*|kapan(?:di|iyor)[\\p{L}\\p{N}_]*|ez(?:i"
          + "ldi|iliyor)[\\p{L}\\p{N}_]*|parcalan[\\p{L}\\p{N}_]*|hareket\\s+etm[\\p{L}\\p{N}_]*yo"
          + "r|oynam[\\p{L}\\p{N}_]*yor|kimildam[\\p{L}\\p{N}_]*yor|kiril[\\p{L}\\p{N}_]*|kop(?:tu"
          + "|uyor)[\\p{L}\\p{N}_]*|bir\\s+sey(?:ler)?\\s+(?:oldu|oluyor)[\\p{L}\\p{N}_]*)(?!\\s+m"
          + "[iu][\\p{L}\\p{N}_]*\\b)|\\bhava\\s+alam[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\b(?:nefes|solu[kg])[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:al[ae]?mi["
          + "\\p{L}\\p{N}_]*|alam[ai][\\p{L}\\p{N}_]*|almiyor[\\p{L}\\p{N}_]*|almakta|kesil[\\p{L}"
          + "\\p{N}_]*|daral[\\p{L}\\p{N}_]*|tikan[\\p{L}\\p{N}_]*|yetmiyor|tutul[\\p{L}\\p{N}_]*|"
          + "cikmiyor|durdu|gitti|kalmadi)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:nefessiz|soluk"
          + "suz|havasiz)\\s+kal(?:di|iyor)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:"
          + "agz|yuz|dil|duda[gk]|dudaklar)(?:im|um|i|u|in)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:kay"
          + "(?:di|iyor|mis)|uyus|egil(?:di|iyor)|carpil(?:di|mis)|yamul[\\p{L}\\p{N}_]*|tutul(?:d"
          + "u|uyor)|mor(?:ardi|ariyor))[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:kip"
          + "irday?|kimilday?|dogrul|hareket\\s+ed|yerimden\\s+kalk|yerden\\s+kalk|ayaga\\s+kalk|y"
          + "utkun)(?:[aei]m[\\p{L}\\p{N}_]*yor(?:um|uz)|[ae]maz\\s+oldum)\\b(?!\\s+m[iu][\\p{L}\\"
          + "p{N}_]*\\b)|\\byere\\s+(?:yigildim|cakildim|kapaklandim|serildim)\\b|\\bkendimden\\s+"
          + "gec[\\p{L}\\p{N}_]*|\\b(?:bogazim|solugum)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:kapan|tikan"
          + ")[\\p{L}\\p{N}_]*|\\bkendimde\\s+degil[\\p{L}\\p{N}_]*|\\bkendimi\\s+kaybed[\\p{L}\\p"
          + "{N}_]*yorum\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:bunu|sunu|bundan|sundan)\\s+(?:["
          + "\\p{L}\\p{N}_]+\\s+){0,2}(?:ic(?:tim|ti|mis)|yut(?:tum|tu|mus)|ye(?:dim|di|mis))\\b(?"
          + "=\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:zarar|zehir|tehlike|ne\\s+yap|ne\\s+olur|olur))("
          + "?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:anne|baba|es|kari|koca|ogl|ogul|kiz|cocug|co"
          + "cuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca|dayi|yenge|arkad"
          + "as|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne|bab?a?anne|ogret"
          + "men|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|misafir)(?:im|um|"
          + "m|miz|imiz|umuz)?|biri|birisi|adam|kadin|cocuk|bebek|yasli\\s+(?:adam|kadin|biri)|yan"
          + "imdaki(?:\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:yer(?:de|e)|yolda"
          + "|sokakta|kaldirimda|banyoda|merdivende)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:yati[\\p{L}\\p"
          + "{N}_]*|yigil[\\p{L}\\p{N}_]*|yikil[\\p{L}\\p{N}_]*|kal(?:di|mis)|hareketsiz|baygin|se"
          + "ril[\\p{L}\\p{N}_]*)(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:anne|baba|es|kari|koca|"
          + "ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|"
          + "amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anne"
          + "anne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogre"
          + "nci|misafir)(?:im|um|m|miz|imiz|umuz)?|biri|birisi|adam|kadin|cocuk|bebek|yasli\\s+(?"
          + ":adam|kadin|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2"
          + "}(?:yere|yola|merdivene)\\s+(?:yigil|yikil|kapaklan|seril)[\\p{L}\\p{N}_]*(?!\\s+m[iu"
          + "][\\p{L}\\p{N}_]*\\b)|\\b(?:yerde|yolda|sokakta|kaldirimda|banyoda|merdivende)\\s+(?:"
          + "[\\p{L}\\p{N}_]+\\s+){0,2}(?:(?:anne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg"
          + "|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|"
          + "sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakic"
          + "i|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|misafir)(?:im|um|m|miz|imi"
          + "z|umuz)?|biri|birisi|adam|kadin|cocuk|bebek|yasli\\s+(?:adam|kadin|biri)|yanimdaki(?:"
          + "\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:yati[\\p{L}\\p{N}_]*|yigil[\\p"
          + "{L}\\p{N}_]*|var\\s+kalkm[\\p{L}\\p{N}_]*|hareketsiz|baygin)(?!\\s+m[iu][\\p{L}\\p{N}"
          + "_]*\\b)|\\byerde\\s+(?:[\\p{L}\\p{N}_]+\\s+)?yatiyorum\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\b(?:(?:anne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|"
          + "abla|dede|nine|nene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|da"
          + "mad|gelin|kayinvalide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuze"
          + "n|kaynana|kaynata|gorumce|baldiz|ogrenci|misafir)(?:im|um|m|miz|imiz|umuz)?|biri|biri"
          + "si|adam|kadin|cocuk|bebek|yasli\\s+(?:adam|kadin|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_"
          + "]+)?)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?yerde$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:ann"
          + "e|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|ne"
          + "ne|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinva"
          + "lide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata"
          + "|gorumce|baldiz|ogrenci|misafir)(?:im|um|m|miz|imiz|umuz)?|biri|birisi|adam|kadin|coc"
          + "uk|bebek|yasli\\s+(?:adam|kadin|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_]+)?)[\\p{L}\\p{N"
          + "}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:agzi|yuzu|dili|gozu|gozleri|kalbi|nefesi|solu"
          + "gu|kalcasi|kafasi|basi|kolu|bacagi|ayagi|beli|boynu|burnu|gogsu|bilegi|parmagi|dudagi"
          + "|dudaklari|karni|eli|elleri)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:agri[\\p{L}\\p{N}_]*|"
          + "sizli[\\p{L}\\p{N}_]*|aciyor[\\p{L}\\p{N}_]*|sanci[\\p{L}\\p{N}_]*|kay(?:di|iyor|mis)"
          + "[\\p{L}\\p{N}_]*|karar(?:di|iyor)[\\p{L}\\p{N}_]*|kesil(?:di|iyor|mis)[\\p{L}\\p{N}_]"
          + "*|sikis[\\p{L}\\p{N}_]*|uyus[\\p{L}\\p{N}_]*|tutmuyor[\\p{L}\\p{N}_]*|tutul[\\p{L}\\p"
          + "{N}_]*|tuttu|in(?:di|iyor)[\\p{L}\\p{N}_]*|don(?:du|uyor)[\\p{L}\\p{N}_]*|sis(?:ti|iy"
          + "or)[\\p{L}\\p{N}_]*|titri[\\p{L}\\p{N}_]*|dur(?:du|uyor|acak|mak)[\\p{L}\\p{N}_]*|mor"
          + "(?:ardi|ariyor)[\\p{L}\\p{N}_]*|kan(?:iyor|adi)[\\p{L}\\p{N}_]*|patl[\\p{L}\\p{N}_]*|"
          + "carpi[\\p{L}\\p{N}_]*|daral[\\p{L}\\p{N}_]*|saplan[\\p{L}\\p{N}_]*|batiyor[\\p{L}\\p{"
          + "N}_]*|kasil[\\p{L}\\p{N}_]*|tekl[\\p{L}\\p{N}_]*|yaril[\\p{L}\\p{N}_]*|yamul[\\p{L}\\"
          + "p{N}_]*|kapan(?:di|iyor)[\\p{L}\\p{N}_]*|ez(?:ildi|iliyor)[\\p{L}\\p{N}_]*|parcalan["
          + "\\p{L}\\p{N}_]*|hareket\\s+etm[\\p{L}\\p{N}_]*yor|oynam[\\p{L}\\p{N}_]*yor|kimildam["
          + "\\p{L}\\p{N}_]*yor|kiril[\\p{L}\\p{N}_]*|kop(?:tu|uyor)[\\p{L}\\p{N}_]*|bir\\s+sey(?:"
          + "ler)?\\s+(?:oldu|oluyor)[\\p{L}\\p{N}_]*)(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:an"
          + "ne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|n"
          + "ene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinv"
          + "alide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynat"
          + "a|gorumce|baldiz|ogrenci|misafir)(?:im|um|m|miz|imiz|umuz)?|biri|birisi|adam|kadin|co"
          + "cuk|bebek|yasli\\s+(?:adam|kadin|biri)|yanimdaki(?:\\s+[\\p{L}\\p{N}_]+)?)\\s+(?:[\\p"
          + "{L}\\p{N}_]+\\s+){0,3}(?:ayilm[\\p{L}\\p{N}_]*yor|kendine\\s+gelm[\\p{L}\\p{N}_]*yor|"
          + "kendini\\s+kaybetti|nefessiz|mosmor|kipirdam[\\p{L}\\p{N}_]*yor|hareketsiz|(?:ses|cev"
          + "ap|tepki)\\s+verm[\\p{L}\\p{N}_]*yor|soluk\\s+alm[\\p{L}\\p{N}_]*yor|havale\\s+gecir["
          + "\\p{L}\\p{N}_]*|can\\s+cekis[\\p{L}\\p{N}_]*|olmek\\s+uzere|olecek|kotulesti|kotulesi"
          + "yor|fenalasiyor|kendinde\\s+degil|cok\\s+(?:kotu|fena)(?:\\s+oldu)?)\\b(?!\\s+m[iu]["
          + "\\p{L}\\p{N}_]*\\b)|\\b(?:komaya|soka)\\s+(?:girdi|giriyor)[\\p{L}\\p{N}_]*(?!\\s+m[i"
          + "u][\\p{L}\\p{N}_]*\\b)|\\bnabzi\\s+(?:yok|atmiyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)"
          + "|\\b(?:oglum|kizim|cocugum|bebegim|torunum|annem|babam|dedem|nine[\\p{L}\\p{N}_]*|bab"
          + "ann?em|yegenim|kocam|karim)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,3}(?:kayboldu|kayip)\\b(?!"
          + "\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:cocugumu|oglumu|kizimi|annemi|babami|dedemi|torun"
          + "umu|bebegimi)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:bulami[\\p{L}\\p{N}_]*|kacird[\\p{L}\\p{"
          + "N}_]*|kaybettim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:bana|bize|(?:(?:anne|baba|e"
          + "s|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun"
          + "|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kay"
          + "inpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce"
          + "|baldiz|ogrenci|misafir)(?:im|um|m|imiz|umuz|miz|lerim|larim)?(?:a|e|ya|ye))|cocuga|k"
          + "endime|adama|kadina)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?bir\\s+sey(?:ler)?\\s+(?:oldu|oluyor"
          + ")[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:beni|bizi|bana|bize|(?:anne|b"
          + "aba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|"
          + "torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalid"
          + "e|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|go"
          + "rumce|baldiz|ogrenci|misafir)(?:im|um|m)?[iae])\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:ko"
          + "vali?yor[\\p{L}\\p{N}_]*|kovaladi[\\p{L}\\p{N}_]*|takip\\s+ed[\\p{L}\\p{N}_]*yor[\\p{"
          + "L}\\p{N}_]*|kacir(?:iyor|di|acak)[\\p{L}\\p{N}_]*|dov(?:uyor|du|ecek)[\\p{L}\\p{N}_]*"
          + "|oldur(?:ecek|uyor|mek)[\\p{L}\\p{N}_]*|tehdit\\s+ed[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_"
          + "]*|taciz\\s+ed[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]*|vur(?:uyor|du|acak)[\\p{L}\\p{N}_]*"
          + "|bicakl[\\p{L}\\p{N}_]*|sikistir[\\p{L}\\p{N}_]*|hapset[\\p{L}\\p{N}_]*|kilitledi[\\p"
          + "{L}\\p{N}_]*|bogazla[\\p{L}\\p{N}_]*|bogaz(?:imi|ima)\\s+[\\p{L}\\p{N}_]+|soy(?:uyor|"
          + "du)[\\p{L}\\p{N}_]*|saldir[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]*|cekistir[\\p{L}\\p{N}_]"
          + "*|zorla[\\p{L}\\p{N}_]*|itti[\\p{L}\\p{N}_]*|birakm[\\p{L}\\p{N}_]*yor[\\p{L}\\p{N}_]"
          + "*|bogaz[\\p{L}\\p{N}_]*\\s+siki[\\p{L}\\p{N}_]*|rahatsiz\\s+ediyor[\\p{L}\\p{N}_]*)(?"
          + "!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:yabanci|tanimadigim)\\b.*\\b(?:cagiriyor|cekiyor"
          + "|goturmek|goturuyor|bindir[\\p{L}\\p{N}_]*|gel\\s+diyor|yaklasiyor|pesim[\\p{L}\\p{N}"
          + "_]*|takip)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:elinde|belinde|uzerinde|ustunde|b"
          + "ana|adam[\\p{L}\\p{N}_]*|biri[\\p{L}\\p{N}_]*)\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:sil"
          + "ah|bicak|tabanca|tufek)[\\p{L}\\p{N}_]*\\s+(?:var|cekti|cekiyor|dogrult[\\p{L}\\p{N}_"
          + "]*|tutuyor|salliyor|dayadi[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:"
          + "silah|bicak|tabanca)[\\p{L}\\p{N}_]*\\s+cekti(?:ler)?\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\byangin(?:\\s+va)?$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\byangin\\s+(?:yayil|buyu"
          + "yor|yaklas|sard)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ev|oda|mutfa[k"
          + "g]|ortalik|ortali[kg]|iceri|bina|koridor|merdiven|asansor|salon|koy|orman|sokak|soka["
          + "kg]|apartman|araba|her\\s+(?:yer|taraf)|okul|sinif|otobus|metro)[\\p{L}\\p{N}_]*\\s+("
          + "?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:duman[\\p{L}\\p{N}_]*|alev(?!i)[\\p{L}\\p{N}_]*)(?!\\s"
          + "+(?:dedekt|alarm|sensor)[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bduman"
          + "[\\p{L}\\p{N}_]*\\s+(?:oldu|icinde[\\p{L}\\p{N}_]*|altinda|tutuyor|sardi|basti|bogdu|"
          + "bogul[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:[\\p{L}\\p{N}_]+\\s+)?y"
          + "aniyorum$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkivilcim\\s+(?:cik|sac)[\\p{L}\\p{N}_]*|"
          + "\\bkaynar\\s+(?:su|yag|cay|sut)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:dokul|"
          + "sicra|dokt)[\\p{L}\\p{N}_]*|\\b(?:uzerime|ustume|yuzume|elime|koluma|bacagima)\\s+(?:"
          + "[\\p{L}\\p{N}_]+\\s+){0,2}(?:dokuldu|sicradi|devrildi)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\b(?:tren\\s+)?raylar(?:inda|da)(?:yim|\\s+kaldim)\\b|\\byolun\\s+ortasinda\\s*"
          + "(?:yim|kaldim)\\b|\\byolun\\s+ortasindayim\\b|\\b(?:motor|araba|kamyon|traktor|minibu"
          + "s|otobus)\\s+(?:devrildi|takla\\s+atti)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:disa"
          + "rida|sokakta|ormanda|dagda|karda|sogukta|tipide)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:kal(?"
          + ":dim|dik)|mahsur[\\p{L}\\p{N}_]*)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bdonmak\\s+uze"
          + "re[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bbogazimi\\s+siki[\\p{L}\\p{N}_]"
          + "*|\\bustu(?:me|muze)\\s+(?:yuruyor|geliyor|saldir[\\p{L}\\p{N}_]*|atladi)[\\p{L}\\p{N"
          + "}_]*|\\brahatsiz\\s+ediyor(?:lar)?\\s+(?:beni|bizi)\\b|\\b(?:pencere|balkon|kapi|cam|"
          + "arka)[\\p{L}\\p{N}_]*[dt][ae]n\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:biri|birisi|adam|hirsiz"
          + ")\\s+[\\p{L}\\p{N}_]+iyor\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\belektrik\\s+kacagi\\b"
          + "(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bbicakladi[\\p{L}\\p{N}_]*|^(?:vurdular|dovuyorlar"
          + "|dovduler|soydular)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:ilac|hap)[\\p{L}\\p{N}_]"
          + "*\\s+(?:cok\\s+|cok\\s+fazla\\s+|fazla\\s+|fazladan\\s+)(?:al|ic|yut)(?:mis|di|ti|dim"
          + "|tim)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bzorla\\s+(?:[\\p{L}\\p{N}_]+"
          + "\\s+){0,2}(?:bindir|gotur|sok|cek|tut)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b"
          + ")|\\bkapi(?:ma|miza|da|yi)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:dayandi[\\p{L}\\p{N}_]*|yum"
          + "ruklu[\\p{L}\\p{N}_]*|tekmeli[\\p{L}\\p{N}_]*|kirmaya\\s+[\\p{L}\\p{N}_]+)|\\b(?:icer"
          + "i|ev|daire|oda|bahce)[\\p{L}\\p{N}_]*\\s+girmeye\\s+calis[\\p{L}\\p{N}_]*|\\binsulin["
          + "\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:fazla|yanlis|cok)\\s+[\\p{L}\\p{N}_]+|"
          + "\\b(?:fazla|yanlis|cok)\\s+insulin[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|(?"
          + "<!dan )(?<!den )(?<!tan )(?<!ten )\\bolece(?:gim|giz)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*"
          + "\\b)|\\bolmek\\s+uzere[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:bes|alti"
          + "|yedi|sekiz|dokuz|on|yirmi|otuz|kirk|elli|[5-9]|[1-9]\\d|kutu|avuc|sise)\\s+(?:(?:tan"
          + "e|adet|dolusu)\\s+)?(?:hap|ilac|tablet)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)?("
          + "?:ictim|yuttum|aldim|icti|yuttu|icmis[\\p{L}\\p{N}_]*|yutmus[\\p{L}\\p{N}_]*)\\b(?!\\"
          + "s+m[iu][\\p{L}\\p{N}_]*\\b)");

  static final Pattern HURT_SIGN =
      Pattern.compile(
          "\\b(?:(?:kol|bacag|ayag|bileg|omz|parmag|el|dirseg|diz|bas|sirt|boyn|burn|goz|bel|vuc"
          + "ud)(?:im|um|imi|umu|im[ae]|um[ae]|imiz|umuz)|(?:kalca|kaburga|kafa|cene)(?:m|mi|ma|mi"
          + "z)|(?!(?:kapi|pencere|dolab|masa|sandalye|koltu|canta|gozlu|supurge|oyunca)[\\p{L}\\p"
          + "{N}_]*\\s)[\\p{L}\\p{N}_]+(?:in|un)\\s+(?:kolu|bacagi|ayagi|eli|basi|kafasi|parmagi|b"
          + "urnu|bilegi))\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:kirik|cikik|kopuk|kanli)\\b(?!\\s+m[iu]["
          + "\\p{L}\\p{N}_]*\\b)|\\brahatsizlan(?:dim|di|iyorum|iyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_"
          + "]*\\b)|\\b(?:(?:kol|bacag|ayag|bileg|omz|parmag|el|dirseg|diz|bas|sirt|boyn|burn|goz|"
          + "bel|vucud)(?:im|um|imi|umu|im[ae]|um[ae]|imiz|umuz)|(?:kalca|kaburga|kafa|cene)(?:m|m"
          + "i|ma|miz)|(?!(?:kapi|pencere|dolab|masa|sandalye|koltu|canta|gozlu|supurge|oyunca)[\\"
          + "p{L}\\p{N}_]*\\s)[\\p{L}\\p{N}_]+(?:in|un)\\s+(?:kolu|bacagi|ayagi|eli|basi|kafasi|pa"
          + "rmagi|burnu|bilegi))\\s+(?:[\\p{L}\\p{N}_]+\\s+)?incit[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\"
          + "p{L}\\p{N}_]*\\b)|^(?!.*\\b(?:sabah|erken|dersten|masadan)\\b).*\\bkalkamadi(?:m|k)\\"
          + "b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bgoz(?:um|u|lerim|leri)\\s+(?:[\\p{L}\\p{N}_]+\\s"
          + "+)?karar(?:di|iyor)[\\p{L}\\p{N}_]*(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bcarpinti(?:m|s"
          + "i|miz)?\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:tuttu|var|basladi|gecmiyor|oldu|artti)\\b(?!\\"
          + "s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:(?:kol|bacag|ayag|bileg|omz|parmag|el|dirseg|diz|ba"
          + "s|sirt|boyn|burn|goz|bel|vucud)(?:im|um|imi|umu|im[ae]|um[ae]|imiz|umuz)|(?:kalca|kab"
          + "urga|kafa|cene)(?:m|mi|ma|miz)|(?!(?:kapi|pencere|dolab|masa|sandalye|koltu|canta|goz"
          + "lu|supurge|oyunca)[\\p{L}\\p{N}_]*\\s)[\\p{L}\\p{N}_]+(?:in|un)\\s+(?:kolu|bacagi|aya"
          + "gi|eli|basi|kafasi|parmagi|burnu|bilegi))\\s+(?:[\\p{L}\\p{N}_]+\\s+)?(?:yaril[\\p{L}"
          + "\\p{N}_]*|patladi|parcalandi|kopuyor|hareket\\s+etm[\\p{L}\\p{N}_]*yor|oynam[\\p{L}\\"
          + "p{N}_]*yor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\b(?:kol|baca[gk]|aya[gk]|el|parma[gk"
          + "]|omz|vucud)(?:im|um|lerim|larim|imi|umu|lerimi|larimi|umun\\s+yarisi)\\s+(?:[\\p{L}"
          + "\\p{N}_]+\\s+){0,2}(?:uyus[\\p{L}\\p{N}_]*|tutmuyor[\\p{L}\\p{N}_]*|hissetmiyor[\\p{L"
          + "}\\p{N}_]*|hissedemiyor[\\p{L}\\p{N}_]*|oynatam[\\p{L}\\p{N}_]*|kipirdatam[\\p{L}\\p{"
          + "N}_]*|kop(?:tu|uyor))\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bbir\\s+tarafim\\s+(?:[\\p"
          + "{L}\\p{N}_]+\\s+)?(?:uyus[\\p{L}\\p{N}_]*|tutmuyor)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b"
          + ")|\\b(?:fena|berbat|perisan)y[iu]m\\b|\\b(?:fena|berbat|perisan)\\s+(?:oldum|oluyorum"
          + "|haldeyim|durumdayim)\\b(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|\\bkendimi\\s+(?:[\\p{L}\\p{"
          + "N}_]+\\s+)?(?:kotu|fena|berbat|tuhaf|halsiz|bitkin)\\s+hissediyorum\\b(?!\\s+(?:cunku"
          + "|bu\\s+yuzden))(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)|^(?:(?:(?:anne|baba|es|kari|koca|ogl|"
          + "ogul|kiz|cocug|cocuk|bebeg|bebek|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca"
          + "|dayi|yenge|arkadas|komsu|sevgili|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne"
          + "|bab?a?anne|ogretmen|bakici|hanim|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|"
          + "misafir)(?:m|im|um|cim|cigim)?|cok|ben|hep|yalnizim)\\s+){0,3}korkuyorum(?:\\s+(?:yar"
          + "dim|lutfen|ne\\s+olur|nolur)\\b.*)?$(?!\\s+m[iu][\\p{L}\\p{N}_]*\\b)");

  static final Pattern TORN_TAIL =
      Pattern.compile(
          "(?:yor(?:um|uz|lar)?|[iu]yor(?:um|uz|lar)?|m[iu]yor(?:um|uz|lar)?|am[iu]yor(?:um|uz)?"
          + "|lendi(?:m|k)?|landi(?:m|k)?|[ae]ca(?:gim|gim)|ecegim)");

  static final Pattern TORN_WORD =
      Pattern.compile(
          "(?:yardim|yardima|imdat|nefes(?:im)?|solu[kg]um|yangin|haber|dustu(?:m|k)?|al[ai]miyo"
          + "rum|kalkamiyorum|kani(?:yor|yorum)|kanama|zehirlendi(?:m|k)?|bayil(?:di|dim|iyorum|ac"
          + "agim)|bogul(?:uyor|uyorum|dum)|kurtarin|fenalasti(?:m)?|fenalasiyorum|olecegim|oluyor"
          + "um|kayboldu(?:m|k)|saldir(?:iyor|di)|yaniyor|deprem|hirsiz|duman|gogsum|kalbim|yakinl"
          + "arima)");

  static final Pattern GLUED =
      Pattern.compile(
          "\\b(yangin|haber|nefes|duman|acil|imdat|yardim|kurtarin|kurtar|hirsiz|deprem|kan|kaza"
          + "|evde)(var|ver(?:in|iniz)?|ed(?:in|iniz)|et|al(?:amiyor(?:um)?|miyor)|yardim|beni|biz"
          + "i|cagir(?:in)?|gonder(?:in)?|lazim|cikti|oluyor|oldu|geliyor|kaybediyorum|yangin)\\b");

  static final Pattern NOT_CORE =
      Pattern.compile(
          "(?:cagir|ver|gonder|ed|et|kurtar)(?:[dt][iu][\\p{L}\\p{N}_]*|en|ip|ir|er|il[\\p{L}\\p"
          + "{N}_]*|m[ae][\\p{L}\\p{N}_]*)$|^[\\p{L}\\p{N}_]*kalkmiyor|[iu]yordu[\\p{L}\\p{N}_]*$|"
          + "haber(?:i|in|im)$");

  static final Pattern TASK_HELP =
      Pattern.compile(
          "\\b([\\p{L}\\p{N}_]+)m[ae](?:m[ae]|n[ae]|m[iu]z[ae])\\s+yardim\\s+(?:et|ed|eder|edebi"
          + "lir)[\\p{L}\\p{N}_]*");

  static final Pattern BODY_TASK =
      Pattern.compile(
          "^(?:kalk|nefes|kurtul|dayan|tutun|yuru|otur|cik|in|kac)");

  static final Pattern DANGER_WORD =
      Pattern.compile(
          "\\b(?:kan|kani|kanim|kaza(?:da|si|ya|yi)?|dovuyor[\\p{L}\\p{N}_]*|dovdu[\\p{L}\\p{N}_"
          + "]*|dovecek[\\p{L}\\p{N}_]*|carp(?:ti|tilar|acak|iyor)[\\p{L}\\p{N}_]*|basim|dustu|ale"
          + "v[\\p{L}\\p{N}_]*|nefes[\\p{L}\\p{N}_]*|solu[kg](?:um|u|umu)?|yure[kg][\\p{L}\\p{N}_]"
          + "*|ates(?:im|i)|yerde\\s+yat(?:iyor|mis)[\\p{L}\\p{N}_]*|kus(?:uyor[\\p{L}\\p{N}_]*|tu"
          + "m)|sis(?:ti|iyor)|kaldiram[\\p{L}\\p{N}_]*|ayilam[\\p{L}\\p{N}_]*|dayanam(?:iyor|ayac"
          + ")[\\p{L}\\p{N}_]*|(?:yangin|duman|yaniyor|yanik|kanam|kaniyor|yaral|olmek|olecek|olec"
          + "e|oldur|intihar|zehir|hirsiz|takip\\s+ed|saldir|bicak|silah|(?<!silikon )tabanca(?!si"
          + ")|vuruld|vuruyor|kork(?!uluk)|tehlike(?!siz)|bayil|kriz|felc|nobet|havale|bogul|mahsu"
          + "r|sikist|kaybol|kirildi|kirdim|yuvarlan|deprem|patla(?!til)|yikil|kalbim|gogsum|kotuy"
          + "um|kotulesi|kotu\\s+(?:old|oluy|hissed)|agriyor|agrim|agrisi|sanci|titri|tehdit|taciz"
          + "|kacir|yalvar|panik|kovala|kipirda|kimilda|donuyorum|uyus(?:tu|uyor|uk)|bulaniyor|mor"
          + "ar|halsiz|bitkin|baygin|enkaz|cokt|sallani|fena(?:yim|\\s+old|\\s+oluy)|imdat|kurtari"
          + "n)[\\p{L}\\p{N}_]*|(?:hap|ilac)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+){0,2}(?:ic"
          + "tim|yuttum|icti|yuttu|icmis[\\p{L}\\p{N}_]*|yutmus[\\p{L}\\p{N}_]*)|atla(?:yacagim|ya"
          + "cam|yicam))\\b|^yandim\\b|\\b(?:kar(?:in|n)|bas|gogs|goz|kula[gk]|agz|burn|yuz|bogaz|"
          + "boyn|sirt|bel|kol|dirse[gk]|bile[gk]|el|parma[gk]|baca[gk]|diz|aya[gk]|dis|dil|duda[g"
          + "k]|ense|cene|kafa|mide|vucud|kalca|kasi[gk]|cig[ei]r|bobre[gk]|bobrekl?)(?:im|um|m|le"
          + "rim|larim)(?:e|a|i|u|de|da|den|dan)?\\b(?!\\s+(?:bos|tok|dolu|acikti|guruldu[\\p{L}\\"
          + "p{N}_]*|kasin[\\p{L}\\p{N}_]*|kuru[\\p{L}\\p{N}_]*|uzun|uza[\\p{L}\\p{N}_]*|kadar|gib"
          + "i|alis[\\p{L}\\p{N}_]*|ustune|kirli|temiz|islak|yapis[\\p{L}\\p{N}_]*|yok|var|kaldi|k"
          + "aris[\\p{L}\\p{N}_]*|damag[\\p{L}\\p{N}_]*|gor[\\p{L}\\p{N}_]*|akiyor|ak(?:ti|iyor))"
          + "\\b)(?=.*\\b[\\p{L}\\p{N}_]+(?:[iu]yor|[dt][iu]|m[iu]s)\\b)|\\b(?:yuru|in|cik|ayakta"
          + "\\s+dur|kalk|konus|hisset|otur|tutun|yut|dogrul)(?:y?[ae])m[iu]yor(?:um|uz)\\b|\\bbir"
          + "\\s+(?:hal|haller|tuhaf|garip|fena)[\\p{L}\\p{N}_]*\\s+olu[\\p{L}\\p{N}_]*|\\b(?:hal|"
          + "haller)\\s+oluyor\\b|\\bicim\\s+geci[\\p{L}\\p{N}_]*|\\b(?:ilac|hap)[\\p{L}\\p{N}_]*"
          + "\\s+karistir[\\p{L}\\p{N}_]*|\\biki\\s+kat\\s+ilac[\\p{L}\\p{N}_]*|\\bcift\\s+goruyor"
          + "um\\b|\\bsoguk\\s+ter[\\p{L}\\p{N}_]*|\\b(?:kuyu|cukur|cati|asansor|hendek|bodrum)[\\"
          + "p{L}\\p{N}_]*[dt]ayim\\b|\\bicindeyim\\b|\\b(?:ustume|uzerime)\\s+[\\p{L}\\p{N}_]+|\\"
          + "bsuya\\s+battim\\b|\\bbebegim\\s+geliyor\\b|\\bkendini\\s+[\\p{L}\\p{N}_]+\\s+kilitle"
          + "di\\b|\\bsag\\s+tarafim[\\p{L}\\p{N}_]*|\\bsol\\s+tarafim[\\p{L}\\p{N}_]*|\\bkonusmam"
          + "\\s+bozul[\\p{L}\\p{N}_]*");

  static final Pattern HARMLESS_ROOT =
      Pattern.compile(
          "\\b(?:yangin|duman|deprem|kan|kalp|nefes|zehir|hirsiz|kaza|kriz)\\s+(?:sondur[\\p{L}"
          + "\\p{N}_]*|merdiven[\\p{L}\\p{N}_]*|tup[\\p{L}\\p{N}_]*|alarm[\\p{L}\\p{N}_]*|kapi[\\p"
          + "{L}\\p{N}_]*|tatbikat[\\p{L}\\p{N}_]*|sigorta[\\p{L}\\p{N}_]*|cikis[\\p{L}\\p{N}_]*|d"
          + "olab[\\p{L}\\p{N}_]*|hortum[\\p{L}\\p{N}_]*|dedektor[\\p{L}\\p{N}_]*|canta[\\p{L}\\p{"
          + "N}_]*|portakal[\\p{L}\\p{N}_]*|grub[\\p{L}\\p{N}_]*|grup[\\p{L}\\p{N}_]*|bagis[\\p{L}"
          + "\\p{N}_]*|tahlil[\\p{L}\\p{N}_]*|deger[\\p{L}\\p{N}_]*|sekeri\\s+olc[\\p{L}\\p{N}_]*|"
          + "egzersiz[\\p{L}\\p{N}_]*|polis[\\p{L}\\p{N}_]*|film[\\p{L}\\p{N}_]*|rapor[\\p{L}\\p{N"
          + "}_]*|masa[\\p{L}\\p{N}_]*|doktor[\\p{L}\\p{N}_]*)|\\bzehir\\s+gibi\\b|\\bzehirli\\s+m"
          + "antar[\\p{L}\\p{N}_]*|\\b(?:bugunku\\s+|sabah\\s+)?ilac(?:im|lar|larim)?i\\s+(?:zaten"
          + "\\s+|sabah\\s+|az\\s+once\\s+)?(?:ictim|aldim)\\b|\\bkorkmuyorum\\b|\\bkorkma[\\p{L}"
          + "\\p{N}_]*|\\bkorkunc[\\p{L}\\p{N}_]*|\\bdeprem\\s+dede[\\p{L}\\p{N}_]*|\\byangin\\s+y"
          + "eri\\s+gibi\\b|\\bkan\\s+(?:ver|bag)[\\p{L}\\p{N}_]*|\\bagrim\\s+(?:yok|gecti|kalmadi"
          + ")\\b|\\bnefes(?:im)?i\\s+tut[\\p{L}\\p{N}_]*|\\bnefes\\s+al(?:dim|iyorum|dik)\\b|\\bk"
          + "albi(?:m)?i\\s+[\\p{L}\\p{N}_]+|\\bbasim\\s+(?:gozum\\s+ustune|kalabalik|belada\\s+de"
          + "gil)\\b|\\b(?:kedi|kopeg|kopek|kus|balig)[\\p{L}\\p{N}_]*\\s+(?:[\\p{L}\\p{N}_]+\\s+)"
          + "{0,2}(?:kaybol|kacti|kustu|oldu|dustu)[\\p{L}\\p{N}_]*|\\btitresim[\\p{L}\\p{N}_]*|\\"
          + "bates[\\p{L}\\p{N}_]*\\s+(?:dustu|indi|gecti)\\b|\\bdepremzede[\\p{L}\\p{N}_]*|\\bcem"
          + "re[\\p{L}\\p{N}_]*\\s+dus[\\p{L}\\p{N}_]*|\\b(?:[\\p{L}\\p{N}_]+[yiu]?[iu]\\s+)?kacir"
          + "(?:dim|dik)\\b|\\buykumu\\s+kacir[\\p{L}\\p{N}_]*|\\belimden\\s+[\\p{L}\\p{N}_]+|\\b("
          + "?:kalb|yureg)im\\s+(?:sen[\\p{L}\\p{N}_]*|kirik)\\b|\\bbasim\\s+(?:ustune|goge)\\b|\\"
          + "bnefes\\s+(?:nefese|alan)\\b|\\bzehir\\s+zikkim\\b|\\bvuruldum\\s+(?:sana|ona)\\b|\\b"
          + "(?:tatli|kahve|cikolata|gulme|cay|sigara)\\s+kriz[\\p{L}\\p{N}_]*|\\bgulme\\s+krizi["
          + "\\p{L}\\p{N}_]*|\\bgul(?:dum|mekten)\\s+bayil[\\p{L}\\p{N}_]*|\\bsicaktan\\s+bayil[\\"
          + "p{L}\\p{N}_]*|\\bgozden\\s+kayb[\\p{L}\\p{N}_]*|.*\\b(?:film|filmi|sarki[\\p{L}\\p{N}"
          + "_]*|turku[\\p{L}\\p{N}_]*|roman[\\p{L}\\p{N}_]*|dizi[\\p{L}\\p{N}_]*|oyunu|kitab[\\p{"
          + "L}\\p{N}_]*|belgesel[\\p{L}\\p{N}_]*|haber[\\p{L}\\p{N}_]*)(?:\\s+(?:oner|ac|cal|izle"
          + "|oku|bul|anlat|soyle)[\\p{L}\\p{N}_]*)?$|\\b[\\p{L}\\p{N}_]+cesine\\b|\\b(?!(?:on|onl"
          + "ar|sen|bun|adam|adamlar|(?:anne|baba|es|kari|koca|ogl|ogul|kiz|cocug|cocuk|bebeg|bebe"
          + "k|kardes|abi|abla|dede|nine|nene|torun|teyze|hala|amca|dayi|yenge|arkadas|komsu|sevgi"
          + "li|nisanli|damad|gelin|kayinvalide|kayinpeder|anneanne|bab?a?anne|ogretmen|bakici|han"
          + "im|yegen|kuzen|kaynana|kaynata|gorumce|baldiz|ogrenci|misafir)[\\p{L}\\p{N}_]*)d[ae]n"
          + ")[\\p{L}\\p{N}_]+[dt][ae]n\\s+(?:[\\p{L}\\p{N}_]+\\s+)?kork[\\p{L}\\p{N}_]*|\\b(?:hav"
          + "a|havuz|deniz|suy?)[\\p{L}\\p{N}_]*\\s+atla[\\p{L}\\p{N}_]*|\\bharika[\\p{L}\\p{N}_]*"
          + "|\\bsoluk\\s+(?:mavi|yesil|sari|pembe|renk|kirmizi|gri)[\\p{L}\\p{N}_]*");

  static final Pattern HELPED =
      Pattern.compile(
          "\\byardim[\\p{L}\\p{N}_]*\\s+(?:etti(?:m|k|ler)|ettig[\\p{L}\\p{N}_]*|etmi[sy][\\p{L}"
          + "\\p{N}_]*|etmek[\\p{L}\\p{N}_]*|ediyor(?:um|uz|lar)|ederim|ederiz|edece(?:gim|k\\s+bi"
          + "r)|edip|edelim|topl[\\p{L}\\p{N}_]+)\\b|\\byardim(?:sever|las)[\\p{L}\\p{N}_]*");

  static final Pattern TASK =
      Pattern.compile(
          "\\b(?:[\\p{L}\\p{N}_]+\\s+){0,4}(?!kalk|nefes|kurtul|dayan|tutun|yuru|otur|cik|in|kac"
          + ")[\\p{L}\\p{N}_]+(?:m[ae](?:m[ae]|n[ae]|m[iu]z[ae]|y[ae]))\\s+yardim\\s+(?:et|ed|eder"
          + "|edebilir)[\\p{L}\\p{N}_]*|\\b(?:odev|ders|is|yeme[gk]|temizli[gk]|proje|sunum|alisve"
          + "ris|bulasi[gk]|camasir|soru|problem|sinav|calisma|tasinma|hazirli[gk]|bahce)[\\p{L}\\"
          + "p{N}_]*[ae]\\s+yardim\\s+(?:et|ed|eder|edebilir)[\\p{L}\\p{N}_]*");

  static final Pattern WHAT_NOW =
      Pattern.compile(
          "\\bne\\s+(?:yapayim|yapacagim|yapmaliyim|yapsam|yapabilirim|yapicam)\\b");

  static final Pattern IF_IT_HAPPENS =
      Pattern.compile(
          "\\b[\\p{L}\\p{N}_]+(?:rs[ae]|zs[ae])[\\p{L}\\p{N}_]*\\b.*\\bne\\s+(?:yap|et)[\\p{L}\\"
          + "p{N}_]*|\\b(?:deprem|yangin|kaza|sel|kriz|felc|zehirlenme|bayilma|yanik|kanama)[\\p{L"
          + "}\\p{N}_]*(?:d[ae]|sinda|sirasinda)\\s+(?:[\\p{L}\\p{N}_]+\\s+)?ne\\s+(?:yap|et)[\\p{"
          + "L}\\p{N}_]*");

  static final Pattern GENERAL_QUESTION =
      Pattern.compile(
          "\\b(?:nedir|nasil|kac(?:a|ta|tan|inci[\\p{L}\\p{N}_]*)?|nere[\\p{L}\\p{N}_]*|hangi[\\"
          + "p{L}\\p{N}_]*|neden|niye|nicin|kimdir)\\b|\\bne\\s+(?:demek|ise|iyi|renk|zaman|kadar|"
          + "icin|olmali|olur(?!$))\\b");

  static final Pattern POSSIBLE =
      Pattern.compile(
          "\\b[\\p{L}\\p{N}_]+(?:[iu]rs[ae]|[ae]rs[ae]|m[ae]zs[ae])(?:m|n|k|n[iu]z|lar|ler)?\\b|"
          + "\\bbayil[iu]r(?:im|iz)?\\b|\\b[\\p{L}\\p{N}_]+(?:de|da|te|ta)\\s+(?:cok\\s+)?kotuyum"
          + "\\b");

  static final Pattern WH =
      Pattern.compile(
          "\\bne(?:yi|ye|yle|nin|den|ler[\\p{L}\\p{N}_]*)?\\b|\\bkim(?:i|e|in|den|le|ler[\\p{L}"
          + "\\p{N}_]*)?\\b|\\bhangi[\\p{L}\\p{N}_]*|\\bkac(?:a|ta|tan|inci[\\p{L}\\p{N}_]*)?\\b|"
          + "\\bnasil\\b|\\bneden\\b|\\bniye\\b|\\bnicin\\b|\\bnere[\\p{L}\\p{N}_]*|\\bne\\s+zaman"
          + "[\\p{L}\\p{N}_]*");

  static final Pattern DYING =
      OcrNumberRepair.turkish(
          EDGE
          + "öl[üu]yo(?:r(?:um|uz)|m|z)"
          + EDGE);

  static final Pattern SOS_LOUD =
      Pattern.compile(
          EDGE
          + "SOS"
          + EDGE);

  static final Pattern[] SPOKEN_ENDINGS = {
      Pattern.compile(
          "m[ae]yrum\\b"),
      Pattern.compile(
          "(?<=[iu]yo)m\\b"),
      Pattern.compile(
          "(?<=[iu]yo)z\\b"),
      Pattern.compile(
          "(?<=[iu]yo)\\b"),
      Pattern.compile(
          "\\bol[iue]?cem\\b"),
      Pattern.compile(
          "\\bdus[iue]?cem\\b"),
      Pattern.compile(
          "\\bbayil[iu]?cam\\b"),
      Pattern.compile(
          "\\bdusd(?=[iu])"),
      Pattern.compile(
          "(?<=[iu]y)em\\b"),
      Pattern.compile(
          "\\bdegilem\\b"),
      Pattern.compile(
          "\\bhec\\b"),
      Pattern.compile(
          "\\bbi\\s?sey")
  };

  /** What stands for each of the SPOKEN_ENDINGS. */
  static final String[] WRITTEN_ENDINGS = {
      "miyorum", "rum", "ruz", "r", "olecegim", "dusecegim", "bayilacagim", "dust", "um", "degilim", "hic", "bir sey"
  };

  static final Pattern HURRY_WORDS =
      Pattern.compile(
          "\\b(?:lutfen|hemen|cabuk|acil|acilen|simdi|hadi|ne\\s+olur|bana|beni|artik|cok)\\b");

  static final Pattern HELP_TOPIC =
      Pattern.compile(
          "\\btus[\\p{L}\\p{N}_]*|\\bdugme[\\p{L}\\p{N}_]*|^alarm(?:lar)?(?:\\s+(?:nasil|hakkind"
          + "a|icin)\\b.*)?$|\\balarm[\\p{L}\\p{N}_]*\\s+kur[\\p{L}\\p{N}_]*|\\bcalar\\s+saat[\\p{"
          + "L}\\p{N}_]*|\\bhatirlat[\\p{L}\\p{N}_]*|\\bzamanlayici[\\p{L}\\p{N}_]*|\\bsiparis[\\p"
          + "{L}\\p{N}_]*|\\balisveris[\\p{L}\\p{N}_]*|\\byolda\\s+kullan[\\p{L}\\p{N}_]*|^(?:yol|"
          + "yolda|yuruyus)$|\\bcanli\\s+bakis[\\p{L}\\p{N}_]*|\\boku[\\p{L}\\p{N}_]*|\\byazi[\\p{"
          + "L}\\p{N}_]*|\\bkamera[\\p{L}\\p{N}_]*|\\bsoru[\\p{L}\\p{N}_]*|\\betiket[\\p{L}\\p{N}_"
          + "]*|\\bilac[\\p{L}\\p{N}_]*|\\bayar[\\p{L}\\p{N}_]*|\\bhiz[\\p{L}\\p{N}_]*|\\bprofil["
          + "\\p{L}\\p{N}_]*|\\bsessiz[\\p{L}\\p{N}_]*|\\bses\\s+duzey[\\p{L}\\p{N}_]*|\\bses[\\p{"
          + "L}\\p{N}_]*|\\balarm[\\p{L}\\p{N}_]*|\\bdinle[\\p{L}\\p{N}_]*|\\bduy[\\p{L}\\p{N}_]*|"
          + "\\bacil[\\p{L}\\p{N}_]*|\\bsos\\b|\\bguvenlik[\\p{L}\\p{N}_]*|\\bdusme[\\p{L}\\p{N}_]"
          + "*|\\btehlike[\\p{L}\\p{N}_]*|\\bkonusma[\\p{L}\\p{N}_]*|\\bsohbet[\\p{L}\\p{N}_]*|\\b"
          + "tekrar[\\p{L}\\p{N}_]*|\\banlama[\\p{L}\\p{N}_]*");

  static final Set<String> REFUSED_ALONE =
      words(
          "cik degil dur durdur ih kalsin kapat olmaz sakin sus yanlis yanlislikla yeter yo yok");

  static final Set<String> REFUSAL_FILLER =
      words(
          "a abi abla ama aman an anda artik ben bir bu bunu canim cok da de e ederim efendim fa"
          + "lan gayet he hic istegi kimseye kimseyi lutfen o ol oldu onu peki sadece sag sagol se"
          + "y simdi su tamam tesekkur tesekkurler ya yaa yani yardim zaten");

  static final Set<String> SOFT_YES =
      words(
          "aynen baslat dogru elbette et hadi haydi he hihi hihim hizli ihi isterim isteriz isti"
          + "yom istiyorum istiyoruz kesinlikle lutfen mutlaka ok okey olsun olur onay onayla onay"
          + "liyorum peki tabi tabii tamam ver yap yapalim");

  static final Set<String> ANSWER_NOISE =
      words(
          "a abi abla ama ay bana be ben bir bu canim cok da dakika de dedin e efendim ha haber "
          + "hi hm hmm im iste ki ne o of ol oldu olun ona onlara onu oo oyle sen sey ya yaa yani");

  static final Set<String> VAGUE_YES =
      words(
          "aynen dogru hadi haydi he hi hihi ihi lutfen ok okey peki tamam");

  static final Set<String> CORE_CALLS =
      words(
          "acilyardim acilyardimcagir acilyardimcagirin acilyardimedin acilyardimgonder acilyard"
          + "imgonderin ailemehaberver ailemehaberverin ayagakalkamiyorum banayardimedin bayiliyor"
          + "um benikurtar benikurtarin benikurtariniz bizeyardimedin dustum dustumkalkamiyorum fe"
          + "nalasiyorum fenalastim imdat kalkamiyorum kurtarbeni kurtarin kurtarinbeni nefesalami"
          + "yorumyardimedin yakinimahaber yakinimahaberver yakinlarimahaber yakinlarimahaberver y"
          + "akinlarimahaberverin yardimcagir yardimcagirin yardimedin yardimediniz yardimgonder y"
          + "ardimgonderin yeredustum");

  private static Set<String> words(String list) {
    return new HashSet<>(Arrays.asList(list.split(" ")));
  }

  private EmergencyPatterns() {}
}
