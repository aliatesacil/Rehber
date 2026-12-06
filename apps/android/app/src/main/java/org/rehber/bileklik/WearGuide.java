package org.rehber.bileklik;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

/**
 * Spoken, step-by-step wear, comfort, and blind one-handed charging guide for all ages.
 *
 * <p>A band that sits in the right place at the right tightness is the one the wearer stops
 * noticing: too tight is felt all day and dampens the pulse sensor, too loose rocks, slides and
 * makes vibrations weak. Diagrams do not help a blind user, so each step is one short spoken
 * sentence with a touch check the user can do with the other hand.
 */
public final class WearGuide {
  static final List<String> STEPS =
      Collections.unmodifiableList(
          Arrays.asList(
              "Bilekliği hangi kolunuza isterseniz takabilirsiniz. Kamera tarafı parmaklarınıza"
                  + " baksın.",
              "Bilek kemiğinizi bulun. Bilekliği kemiğin bir parmak eni yukarısına, kol tarafına"
                  + " koyun. Böylece bileğinizi büktüğünüzde elinize değmez.",
              "Kayışı sarıp kapatın. Kayışın altından bir parmağınız sıkışmadan geçebilmeli. Daha"
                  + " sıkı olursa gün boyu hissedilir.",
              "Bilekliği hafifçe sağa sola çevirin. Yerinde kalmalı, kaymamalı. Kayarsa kayışı bir"
                  + " kademe sıkın.",
              "Alt yüzdeki nabız sensörü cildinize değmeli. Bastırınca boşluk hissediyorsanız"
                  + " kayışı bir kademe sıkın.",
              "Tuşları kabartma işaretlerinden tanıyın. Durdurma tuşu her durumda her şeyi"
                  + " susturur.",
              "Kamerayı kullanmadığınızda mahremiyet kapağını kapatın. Kapalı olduğunu"
                  + " parmağınızla kontrol edin.",
              "Şarj için bilekliği manyetik yuvaya bırakın; oturunca iki uzun, yumuşak"
                  + " titreşim hissedersiniz. Tek elle kolayca ayrılır.",
              "Bileklik ısınırsa çıkarıp birkaç dakika dinlendirin. Şarj ederken kolunuzda"
                  + " tutmayın.",
              "Cildinizi kuru ve temiz tutun. Uyurken kayışı bir kademe gevşetin ya da bilekliği"
                  + " çıkarın."));

  private static final String CHILD_TIP =
      "Küçük bileklerde bilekliği biraz daha yukarı, önkolun geniş yerine takın. Güvenli kayış"
          + " takılınca kolayca açılır.";

  private static final String SENIOR_TIP =
      "Hassas veya ince cilt için kayışı bir kademe gevşek takın. Sıkma hissi olmamalı; nabız"
          + " sensörü yine cilde değer.";

  private List<String> activeSteps = STEPS;
  private int index = -1;

  public WearGuide() {}

  public WearGuide(UserProfile profile) {
    setProfile(profile);
  }

  public void setProfile(UserProfile profile) {
    activeSteps = stepsFor(profile);
    if (index >= activeSteps.size()) index = -1;
  }

  public static List<String> stepsFor(UserProfile profile) {
    if (profile == UserProfile.CHILD) {
      ArrayList<String> out = new ArrayList<>(STEPS.size() + 1);
      out.add(STEPS.get(0));
      out.add(CHILD_TIP);
      out.addAll(STEPS.subList(1, STEPS.size()));
      return Collections.unmodifiableList(out);
    }
    if (profile == UserProfile.SENIOR) {
      ArrayList<String> out = new ArrayList<>(STEPS.size() + 1);
      out.add(STEPS.get(0));
      out.add(STEPS.get(1));
      out.add(SENIOR_TIP);
      out.addAll(STEPS.subList(2, STEPS.size()));
      return Collections.unmodifiableList(out);
    }
    return STEPS;
  }

  /** Speaks the next step; wraps to the beginning after the last step. */
  public String next() {
    index = (index + 1) % activeSteps.size();
    return label(index, activeSteps);
  }

  /** Repeats the current step (or the first one if nothing was spoken yet). */
  public String repeat() {
    if (index < 0) index = 0;
    return label(index, activeSteps);
  }

  public String previous() {
    index = index <= 0 ? activeSteps.size() - 1 : index - 1;
    return label(index, activeSteps);
  }

  public int position() {
    return index;
  }

  public void reset() {
    index = -1;
  }

  public int count() {
    return activeSteps.size();
  }

  public static int size() {
    return STEPS.size();
  }

  static String label(int i) {
    return label(i, STEPS);
  }

  static String label(int i, List<String> list) {
    return "Adım " + (i + 1) + " / " + list.size() + ". " + list.get(i);
  }
}
