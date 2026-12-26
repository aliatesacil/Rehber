package org.rehber.bileklik;

import android.app.Activity;
import android.content.ClipData;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.provider.MediaStore;
import androidx.core.content.FileProvider;
import com.google.mlkit.vision.barcode.BarcodeScannerOptions;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import java.io.File;
import java.io.IOException;

/**
 * Photo of the server's setup QR code ({@link SetupQr}, {@code services/ocr/setup_qr.py}), shared
 * by the bracelet setup and the assistant screens. The camera app takes one photo into the app's
 * cache; ML Kit's bundled model decodes it on the phone (offline) and the photo is deleted right
 * after, because it shows the token. Nothing is sent anywhere.
 */
final class SetupQrPhoto {
  /** Results arrive on the main thread and never after the activity has finished. */
  interface Callback {
    void code(SetupQr q);

    void failed(String message);
  }

  /** The photo file and the camera intent that writes it. */
  static final class Shot {
    final File photo;
    final Intent intent;

    Shot(File photo, Intent intent) {
      this.photo = photo;
      this.intent = intent;
    }
  }

  /**
   * The one place the photo is written: a fixed name, so an activity recreated while the camera
   * app was in front (the system may end it) finds the photo again from its saved "scan pending"
   * flag, and a photo left by a scan that never came back can be deleted on the next start.
   */
  static File photoFile(Context context) {
    return new File(new File(context.getCacheDir(), "ocr"), "setup-qr.jpg");
  }

  /** Deletes a leftover photo (it shows the token). Call when no scan is pending. */
  static void deleteStale(Context context) {
    File f = photoFile(context);
    if (f.exists() && !f.delete()) f.deleteOnExit();
  }

  /** Prepares the capture; the caller starts {@link Shot#intent} with startActivityForResult. */
  static Shot prepare(Context context) throws IOException {
    File photo = photoFile(context);
    File folder = photo.getParentFile();
    if (folder == null || (!folder.exists() && !folder.mkdirs())) throw new IOException("Klasör açılamadı");
    if (photo.exists() && !photo.delete()) throw new IOException("Eski fotoğraf silinemedi");
    Uri uri = FileProvider.getUriForFile(context, context.getPackageName() + ".files", photo);
    Intent i = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
    i.putExtra(MediaStore.EXTRA_OUTPUT, uri);
    i.setClipData(ClipData.newRawUri("photo", uri));
    i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
    return new Shot(photo, i);
  }

  /**
   * Decodes the photo (when one was taken) and deletes it in every case. A cancelled capture is
   * silent; a capture that reports success without a photo is said.
   */
  static void read(Activity a, File photo, boolean taken, Callback callback) {
    if (photo == null) return;
    if (!taken) {
      photo.delete();
      return;
    }
    if (!photo.exists() || photo.length() == 0) {
      photo.delete();
      callback.failed("Fotoğraf alınamadı. Yeniden dene.");
      return;
    }
    InputImage image;
    try {
      image = InputImage.fromFilePath(a, Uri.fromFile(photo));
    } catch (IOException e) {
      photo.delete();
      callback.failed("Fotoğraf okunamadı. Yeniden dene.");
      return;
    }
    BarcodeScanning.getClient(
            new BarcodeScannerOptions.Builder().setBarcodeFormats(Barcode.FORMAT_QR_CODE).build())
        .process(image)
        .addOnSuccessListener(
            codes -> {
              if (a.isFinishing() || a.isDestroyed()) return;
              String raw = null;
              for (Barcode b : codes) {
                String v = b.getRawValue();
                if (v != null && (raw == null || v.startsWith(SetupQr.PREFIX))) raw = v;
              }
              if (raw == null) {
                callback.failed(
                    "Fotoğrafta karekod bulunamadı. Karekodu ekranın ortasına alıp yeniden dene.");
                return;
              }
              SetupQr q;
              try {
                q = SetupQr.parse(raw);
              } catch (IllegalArgumentException e) {
                callback.failed(e.getMessage());
                return;
              }
              callback.code(q);
            })
        .addOnFailureListener(
            e -> {
              if (!a.isFinishing() && !a.isDestroyed()) callback.failed("Karekod çözülemedi. Yeniden dene.");
            })
        .addOnCompleteListener(t -> photo.delete());
  }

  private SetupQrPhoto() {}
}
