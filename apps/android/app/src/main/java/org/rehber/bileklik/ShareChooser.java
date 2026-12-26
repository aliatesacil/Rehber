package org.rehber.bileklik;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import java.util.ArrayList;
import java.util.List;

/**
 * Every share sheet of the app ("Metni paylaş", "Konumumu paylaş", the route JSON, the emergency
 * message) is built here, and none of them offers REHBER's own share targets. "REHBER ile oku"
 * ({@link ShareReadActivity}) accepts text/plain, so without this it is the first choice in the
 * emergency share sheet: a stressed user could pick it and the message would only be read aloud,
 * never sent. {@code Intent.EXTRA_EXCLUDE_COMPONENTS} exists since API 24 (minSdk is 26).
 *
 * <p>{@code ShareChooserTest} keeps {@link #OWN_SHARE_TARGETS} in step with the manifest's
 * ACTION_SEND filters and checks that no other source calls {@code Intent.createChooser}.
 */
final class ShareChooser {
  /** This app's activities that accept ACTION_SEND. */
  static final Class<?>[] OWN_SHARE_TARGETS = {ShareReadActivity.class};

  /** Fully qualified class names of {@link #OWN_SHARE_TARGETS}. */
  static List<String> ownTargetNames() {
    List<String> out = new ArrayList<>();
    for (Class<?> c : OWN_SHARE_TARGETS) out.add(c.getName());
    return out;
  }

  /** The system chooser for {@code send}, without this app's own share targets. */
  static Intent create(Context context, Intent send, String title) {
    Intent chooser = Intent.createChooser(send, title);
    ComponentName[] own = new ComponentName[OWN_SHARE_TARGETS.length];
    for (int i = 0; i < own.length; i++) own[i] = new ComponentName(context, OWN_SHARE_TARGETS[i]);
    chooser.putExtra(Intent.EXTRA_EXCLUDE_COMPONENTS, own);
    return chooser;
  }

  private ShareChooser() {}
}
