package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * "Acil durum tatbikatı": walks the real {@link EmergencyPlan} chain (confirmation, countdown,
 * channel, contacts, message, location) for one trigger and says what <em>would</em> happen,
 * without sending an SMS, opening the share sheet, dialling or touching the rate-limit gate. It
 * only produces text; the caller speaks and shows it. Problems that would make a real emergency
 * fail are listed separately so they can be fixed before they matter.
 */
public final class SosDrill {
  public static final class Inputs {
    public UserProfile profile = UserProfile.STANDARD;
    public EmergencyPlan.Reason reason = EmergencyPlan.Reason.MANUAL_SOS;
    public List<String> contacts = Collections.emptyList();
    public boolean smsPermission, canSendSms;
    public EmergencyPlan.Fix fix;
    public int batteryPercent = -1;
    public int hour, minute;
    public boolean braceletConnected, backgroundMode;
    /** Android 13+: false when POST_NOTIFICATIONS is denied (the background failure alert). */
    public boolean notificationsAllowed = true;
  }

  public static final class Plan {
    public final List<String> steps;
    public final List<String> problems;
    /** The exact SMS text a real emergency would send now. */
    public final String message;
    public final EmergencyPlan.Channel channel;

    Plan(List<String> steps, List<String> problems, String message, EmergencyPlan.Channel channel) {
      this.steps = Collections.unmodifiableList(steps);
      this.problems = Collections.unmodifiableList(problems);
      this.message = message;
      this.channel = channel;
    }

    public String speech() {
      return String.join(" ", steps);
    }
  }

  public static Plan plan(Inputs in) {
    UserProfile profile = in.profile == null ? UserProfile.STANDARD : in.profile;
    EmergencyPlan.Reason reason = in.reason == null ? EmergencyPlan.Reason.MANUAL_SOS : in.reason;
    List<String> contacts = in.contacts == null ? Collections.<String>emptyList() : in.contacts;
    List<String> steps = new ArrayList<>();
    List<String> problems = new ArrayList<>();

    steps.add("Acil yardım tatbikatı. Bu bir denemedir: SMS gönderilmez, kimse aranmaz.");
    switch (reason) {
      case FALL_CONFIRMED:
        steps.add(
            "Gerçekte bileklik düşmeyi algılar ve iyi misin diye sorar; iptal edilmezse bu adımlar"
                + " başlar.");
        break;
      case BRACELET_SOS:
        steps.add("Gerçekte bileklikteki acil yardım düğmesiyle başlar.");
        break;
      case MANUAL_SOS:
      default:
        steps.add("Gerçekte Acil yardım düğmesiyle ya da sesli komutla başlar.");
    }
    if (EmergencyPlan.requiresConfirmation(profile, reason))
      steps.add("Bu profilde önce Gönderilsin mi diye onay sorulur.");
    int seconds = EmergencyPlan.countdownSeconds(profile, reason);
    steps.add(
        seconds > 0
            ? "Sonra " + seconds + " saniye geri sayılır; bu sürede İptal'e dokunarak ya da iptal"
                + " diyerek vazgeçebilirsin."
            : "Onaydan sonra mesaj beklemeden gider.");

    EmergencyPlan.Channel channel =
        EmergencyPlan.channel(contacts.size(), in.smsPermission, in.canSendSms);
    if (channel == EmergencyPlan.Channel.SMS) {
      StringBuilder who = new StringBuilder("Mesaj SMS ile şu kişilere giderdi: ");
      String[] ordinals = {"birinci", "ikinci", "üçüncü"};
      for (int i = 0; i < contacts.size(); i++) {
        if (i > 0) who.append("; ");
        who.append(ordinals[Math.min(i, ordinals.length - 1)])
            .append(", ")
            .append(EmergencyPlan.spoken(contacts.get(i)));
      }
      steps.add(who.append('.').toString());
    } else {
      steps.add(
          "SMS gitmezdi; bunun yerine paylaşım ekranı açılırdı. Telefon kilitliyken ya da uygulama"
              + " arka plandayken bu ekran açılamayabilir.");
    }
    if (contacts.isEmpty())
      problems.add("Kayıtlı acil kişi yok. Acil kişiler ekranından en az bir cep numarası ekle.");
    else if (!in.canSendSms)
      problems.add("Bu telefon şu an SMS gönderemiyor veya SIM kart hazır değil.");
    else if (!in.smsPermission)
      problems.add("SMS izni yok. İzin verilmezse mesaj otomatik gitmez.");

    if (in.fix != null && in.fix.isValid()) {
      String acc =
          Float.isNaN(in.fix.accuracyM) || in.fix.accuracyM <= 0
              ? ""
              : ", doğruluk yaklaşık " + Math.round(in.fix.accuracyM) + " metre";
      String age = EmergencyPlan.agePhrase(in.fix.ageMs);
      steps.add("Konumun mesaja eklenirdi" + acc + (age.isEmpty() ? "" : ", " + age) + ".");
      if (in.fix.ageMs > EmergencyPlan.STALE_FIX_MS)
        problems.add("Bilinen konum eski. Konum açık mı, açık alanda bir kez kontrol et.");
    } else {
      steps.add("Şu an konum yok; mesaj konumsuz giderdi.");
      problems.add("Konum alınamıyor. Telefonun konum özelliği ve konum izni açık olmalı.");
    }

    String message =
        EmergencyPlan.compose(reason, in.fix, in.batteryPercent, in.hour, in.minute);
    steps.add("Gidecek mesaj şu: " + message.replace('\n', ' '));

    boolean fromBand =
        reason == EmergencyPlan.Reason.FALL_CONFIRMED || reason == EmergencyPlan.Reason.BRACELET_SOS;
    if (fromBand && !in.braceletConnected)
      problems.add("Bileklik bağlı değil; bileklikten gelen düşme ve acil yardım telefona ulaşmaz.");
    if (fromBand && !in.backgroundMode)
      problems.add(
          "Arka planda çalış kapalı; uygulama ekranda değilken bileklikten gelen acil uyarı"
              + " gecikebilir ya da hiç ulaşmayabilir.");
    if (!in.notificationsAllowed)
      problems.add("Bildirim izni yok; arka planda mesaj gidemezse uyarı gösterilemez.");

    if (problems.isEmpty()) steps.add("Sorun görünmüyor.");
    else steps.add(problems.size() + " sorun var: " + String.join(" ", problems));
    steps.add("Tatbikat bitti. Hiçbir mesaj gönderilmedi.");
    return new Plan(steps, problems, message, channel);
  }

  private SosDrill() {}
}
