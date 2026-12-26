package org.rehber.bileklik;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;

/**
 * Invisible router for launcher shortcuts, Quick Settings tiles and in-app offers (not exported:
 * the launcher starts shortcut intents as this app, tiles run in this process). It issues a
 * single-use {@link QuickActions} ticket and opens the right screen in the right mode; then it
 * finishes at once ({@code Theme.NoDisplay}).
 */
public final class QuickActionActivity extends Activity {
  @Override
  protected void onCreate(Bundle state) {
    super.onCreate(state);
    String action = QuickActions.fromIntentAction(getIntent().getAction());
    if (action != null) {
      try {
        startActivity(target(this, action));
      } catch (ActivityNotFoundException | SecurityException ignored) {
        // Nothing to open: the launcher shows nothing either way.
      }
    }
    finish();
  }

  /** The screen for {@code action}, with a fresh ticket where MainActivity needs one. */
  static Intent target(Context context, String action) {
    if (QuickActions.ASSISTANT.equals(action)) {
      return new Intent(context, PhoneAssistantActivity.class)
          .putExtra(PhoneAssistantActivity.EXTRA_ENTRY, PhoneAssistantActivity.ENTRY_SHORTCUT)
          .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    }
    if (QuickActions.BRIEFING.equals(action)) {
      // The assistant screen asks "günün özeti" as soon as the server is known.
      return new Intent(context, PhoneAssistantActivity.class)
          .putExtra(PhoneAssistantActivity.EXTRA_ENTRY, PhoneAssistantActivity.ENTRY_SHORTCUT)
          .putExtra(PhoneAssistantActivity.EXTRA_ASK, QuickActions.BRIEFING_QUESTION)
          .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    }
    return new Intent(context, MainActivity.class)
        .putExtra(QuickActions.EXTRA_ACTION, action)
        .putExtra(QuickActions.EXTRA_TICKET, QuickActions.issue(action, SystemClock.elapsedRealtime()))
        .addFlags(
            Intent.FLAG_ACTIVITY_NEW_TASK
                | Intent.FLAG_ACTIVITY_CLEAR_TOP
                | Intent.FLAG_ACTIVITY_SINGLE_TOP);
  }

  /** The router intent for an action (tiles and in-app offers). */
  static Intent routerIntent(Context context, String action) {
    return new Intent(context, QuickActionActivity.class).setAction(QuickActions.intentAction(action));
  }
}
