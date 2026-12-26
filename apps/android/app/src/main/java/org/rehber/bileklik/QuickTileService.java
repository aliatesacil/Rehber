package org.rehber.bileklik;

import android.app.PendingIntent;
import android.content.Intent;
import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

/**
 * Quick Settings tiles ("Hızlı oku", "Asistana sor"): one tap from anywhere opens the screen in its
 * mode through {@link QuickActionActivity}. They are buttons, not switches (TOGGLEABLE_TILE=false
 * in the manifest; the state text says what a tap does). On a locked phone the user unlocks first:
 * neither the camera reader nor the assistant runs over the lock screen.
 */
public abstract class QuickTileService extends TileService {
  /** The {@link QuickActions} action this tile opens. */
  abstract String action();

  abstract String label();

  /** What a tap does, read by TalkBack instead of "on"/"off". */
  abstract String hint();

  @Override
  public void onStartListening() {
    super.onStartListening();
    Tile t = getQsTile();
    if (t == null) return;
    t.setState(Tile.STATE_INACTIVE);
    t.setLabel(label());
    t.setContentDescription(label() + ". " + hint());
    if (Build.VERSION.SDK_INT >= 29) t.setSubtitle("REHBER");
    if (Build.VERSION.SDK_INT >= 30) t.setStateDescription(hint());
    t.updateTile();
  }

  @Override
  public void onClick() {
    super.onClick();
    if (isLocked()) unlockAndRun(this::open);
    else open();
  }

  // Before Android 14 the Intent form is the only one; from 14 on the PendingIntent form is used.
  @SuppressWarnings("deprecation")
  @android.annotation.SuppressLint("StartActivityAndCollapseDeprecated")
  private void open() {
    Intent i = QuickActionActivity.routerIntent(this, action()).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
    try {
      if (Build.VERSION.SDK_INT >= 34) {
        startActivityAndCollapse(
            PendingIntent.getActivity(
                this, action().hashCode(), i, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT));
      } else {
        startActivityAndCollapse(i);
      }
    } catch (RuntimeException ignored) {
      // A missing activity cannot crash the system UI's tile.
    }
  }

  /** "Hızlı oku": the live camera reader, on the phone. */
  public static final class Read extends QuickTileService {
    @Override
    String action() {
      return QuickActions.READ;
    }

    @Override
    String label() {
      return "Hızlı oku";
    }

    @Override
    String hint() {
      return "Kamerayla yazı okumayı açar";
    }
  }

  /** "Asistana sor": the server assistant by voice or typing. */
  public static final class Assistant extends QuickTileService {
    @Override
    String action() {
      return QuickActions.ASSISTANT;
    }

    @Override
    String label() {
      return "Asistana sor";
    }

    @Override
    String hint() {
      return "Asistanla konuşmayı açar";
    }
  }
}
