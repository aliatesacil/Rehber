package org.rehber.bileklik;

import android.bluetooth.BluetoothDevice;
import android.bluetooth.le.ScanFilter;
import android.bluetooth.le.ScanResult;
import android.companion.AssociationInfo;
import android.companion.AssociationRequest;
import android.companion.BluetoothLeDeviceFilter;
import android.companion.CompanionDeviceManager;
import android.companion.ObservingDevicePresenceRequest;
import android.content.Context;
import android.content.Intent;
import android.content.IntentSender;
import android.content.pm.PackageManager;
import android.net.MacAddress;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.ParcelUuid;
import android.os.Parcelable;
import androidx.annotation.RequiresApi;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/**
 * {@link CompanionGateway} on the phone: CompanionDeviceManager with a Bluetooth LE filter for the
 * wristband (its GATT service, or a "Rehber …" name; a known address narrows it to one device), the
 * "watch" profile on Android 13+ and the executor callbacks there, the old callbacks on 26–32.
 * Every call is guarded: a phone whose CDM misbehaves gets {@code failed(...)} or {@code false},
 * never a crash, and setup goes on without the association.
 */
final class AndroidCompanionGateway implements CompanionGateway {
  private final Context context;
  private final Handler main = new Handler(Looper.getMainLooper());

  AndroidCompanionGateway(Context context) {
    this.context = context;
  }

  private CompanionDeviceManager cdm() {
    if (!available()) return null;
    return context.getSystemService(CompanionDeviceManager.class);
  }

  @Override
  public boolean available() {
    PackageManager pm = context.getPackageManager();
    return pm != null && pm.hasSystemFeature(PackageManager.FEATURE_COMPANION_DEVICE_SETUP);
  }

  @Override
  @SuppressWarnings("deprecation") // getAssociations() is the only call before Android 13
  public List<String> associations() {
    List<String> out = new ArrayList<>();
    CompanionDeviceManager m = cdm();
    if (m == null) return out;
    try {
      if (Build.VERSION.SDK_INT >= 33) {
        for (AssociationInfo a : m.getMyAssociations()) {
          MacAddress mac = a.getDeviceMacAddress();
          String n = mac == null ? null : CompanionPairing.normalize(mac.toString());
          if (n != null) out.add(n);
        }
      } else {
        for (String a : m.getAssociations()) {
          String n = CompanionPairing.normalize(a);
          if (n != null) out.add(n);
        }
      }
    } catch (RuntimeException e) {
      // CDM service missing or refusing: no association known.
    }
    return out;
  }

  private static AssociationRequest request(CompanionPairing.Plan plan) {
    List<BluetoothLeDeviceFilter> filters = new ArrayList<>();
    if (plan.address != null) {
      filters.add(
          new BluetoothLeDeviceFilter.Builder()
              .setScanFilter(new ScanFilter.Builder().setDeviceAddress(plan.address).build())
              .build());
    } else {
      filters.add(
          new BluetoothLeDeviceFilter.Builder()
              .setScanFilter(
                  new ScanFilter.Builder().setServiceUuid(ParcelUuid.fromString(plan.serviceUuid)).build())
              .build());
      filters.add(new BluetoothLeDeviceFilter.Builder().setNamePattern(Pattern.compile(plan.namePattern)).build());
    }
    AssociationRequest.Builder b = new AssociationRequest.Builder().setSingleDevice(plan.singleDevice);
    for (BluetoothLeDeviceFilter f : filters) b.addDeviceFilter(f);
    if (plan.watchProfile && Build.VERSION.SDK_INT >= 33) b.setDeviceProfile(AssociationRequest.DEVICE_PROFILE_WATCH);
    return b.build();
  }

  @Override
  @SuppressWarnings("deprecation") // onDeviceFound and associate(…, Handler) before Android 13
  public void associate(CompanionPairing.Plan plan, Result result) {
    CompanionDeviceManager m = cdm();
    if (m == null) {
      result.failed("Bu telefon eşlik eden cihaz özelliğini desteklemiyor. Kurulum yine çalışır.");
      return;
    }
    CompanionDeviceManager.Callback cb =
        new CompanionDeviceManager.Callback() {
          @Override
          public void onDeviceFound(IntentSender sender) {
            main.post(() -> result.pending(sender));
          }

          @Override
          public void onAssociationPending(IntentSender sender) {
            main.post(() -> result.pending(sender));
          }

          @Override
          public void onAssociationCreated(AssociationInfo info) {
            String a = null;
            if (Build.VERSION.SDK_INT >= 33) {
              MacAddress mac = info.getDeviceMacAddress();
              a = mac == null ? null : CompanionPairing.normalize(mac.toString());
            }
            final String address = a;
            main.post(
                () -> {
                  if (address != null) result.created(address);
                  else result.failed("Bileklik tanıtıldı ama adresi okunamadı. Yeniden dene.");
                });
          }

          @Override
          public void onFailure(CharSequence error) {
            main.post(
                () ->
                    result.failed(
                        "Bileklik bulunamadı ya da tanıtma tamamlanmadı. Bileklik açık ve yakında mı?"
                            + " Kurulum yine çalışır."));
          }
        };
    try {
      AssociationRequest r = request(plan);
      if (Build.VERSION.SDK_INT >= 33) m.associate(r, context.getMainExecutor(), cb);
      else m.associate(r, cb, main);
    } catch (RuntimeException e) {
      result.failed("Sistem tanıtma penceresini açamadı. Kurulum yine çalışır.");
    }
  }

  @Override
  @SuppressWarnings("deprecation")
  public String addressFromResult(Intent data) {
    if (data == null) return null;
    try {
      if (Build.VERSION.SDK_INT >= 33) {
        AssociationInfo info = data.getParcelableExtra(CompanionDeviceManager.EXTRA_ASSOCIATION, AssociationInfo.class);
        MacAddress mac = info == null ? null : info.getDeviceMacAddress();
        if (mac != null) return CompanionPairing.normalize(mac.toString());
      }
      Parcelable p = data.getParcelableExtra(CompanionDeviceManager.EXTRA_DEVICE);
      if (p instanceof ScanResult) return CompanionPairing.normalize(((ScanResult) p).getDevice().getAddress());
      if (p instanceof BluetoothDevice) return CompanionPairing.normalize(((BluetoothDevice) p).getAddress());
    } catch (RuntimeException e) {
      // a result we cannot read
    }
    return null;
  }

  @Override
  @SuppressWarnings("deprecation")
  public boolean disassociate(String address) {
    CompanionDeviceManager m = cdm();
    String target = CompanionPairing.normalize(address);
    if (m == null || target == null) return false;
    try {
      if (Build.VERSION.SDK_INT >= CompanionPairing.PRESENCE_REQUEST_MIN_SDK) {
        ObservingDevicePresenceRequest r = presenceRequest(m, target);
        if (r != null) {
          try {
            m.stopObservingDevicePresence(r);
          } catch (RuntimeException ignored) {
            // not observed
          }
        }
      }
      if (Build.VERSION.SDK_INT >= 31) {
        try {
          m.stopObservingDevicePresence(target);
        } catch (RuntimeException ignored) { // includes DeviceNotAssociatedException
          // not observed
        }
      }
      if (Build.VERSION.SDK_INT >= 33) {
        for (AssociationInfo a : m.getMyAssociations()) {
          MacAddress mac = a.getDeviceMacAddress();
          if (mac != null && target.equals(CompanionPairing.normalize(mac.toString()))) {
            m.disassociate(a.getId());
            return true;
          }
        }
        return false;
      }
      m.disassociate(target);
      return true;
    } catch (RuntimeException e) {
      return false;
    }
  }

  @Override
  @SuppressWarnings("deprecation") // the per-address call before Android 16
  public boolean observePresence(String address) {
    CompanionDeviceManager m = cdm();
    String target = CompanionPairing.normalize(address);
    if (m == null || target == null || Build.VERSION.SDK_INT < 31) return false;
    // Android 16+: per association id; reports arrive in BandPresenceService.onDevicePresenceEvent.
    if (Build.VERSION.SDK_INT >= CompanionPairing.PRESENCE_REQUEST_MIN_SDK) {
      ObservingDevicePresenceRequest r = presenceRequest(m, target);
      if (r != null) {
        try {
          m.startObservingDevicePresence(r);
          return true;
        } catch (RuntimeException e) {
          // fall back to the per-address call
        }
      }
    }
    try {
      m.startObservingDevicePresence(target);
      return true;
    } catch (RuntimeException e) { // includes DeviceNotAssociatedException
      return false;
    }
  }

  /** The presence request for this app's association with {@code target}, or null. */
  @RequiresApi(36)
  private static ObservingDevicePresenceRequest presenceRequest(CompanionDeviceManager m, String target) {
    try {
      for (AssociationInfo a : m.getMyAssociations()) {
        MacAddress mac = a.getDeviceMacAddress();
        if (mac != null && target.equals(CompanionPairing.normalize(mac.toString())))
          return new ObservingDevicePresenceRequest.Builder().setAssociationId(a.getId()).build();
      }
    } catch (RuntimeException ignored) {
      // associations unreadable
    }
    return null;
  }
}
