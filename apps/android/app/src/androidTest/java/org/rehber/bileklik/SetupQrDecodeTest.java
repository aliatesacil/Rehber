package org.rehber.bileklik;

import static org.junit.Assert.*;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import androidx.test.ext.junit.runners.AndroidJUnit4;
import androidx.test.platform.app.InstrumentationRegistry;
import com.google.android.gms.tasks.Tasks;
import com.google.mlkit.vision.barcode.BarcodeScanner;
import com.google.mlkit.vision.barcode.BarcodeScannerOptions;
import com.google.mlkit.vision.barcode.BarcodeScanning;
import com.google.mlkit.vision.barcode.common.Barcode;
import com.google.mlkit.vision.common.InputImage;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.TimeUnit;
import org.junit.Test;
import org.junit.runner.RunWith;

/**
 * The setup QR code through the real, bundled ML Kit barcode model on Android, as the setup screen
 * decodes the camera photo (WristbandSetupActivity.readSetupQr). The pictures are the densest code
 * services/ocr/setup_qr.py can print (a 127-character token, version 10), photographed-like: straight,
 * at an angle with blur and glare, and a harder angle (made with segno + OpenCV, see README).
 */
@RunWith(AndroidJUnit4.class)
public class SetupQrDecodeTest {
  private static String asset(Context c, String name) throws Exception {
    try (InputStream in = c.getAssets().open(name)) {
      return new String(in.readAllBytes(), StandardCharsets.UTF_8).trim();
    }
  }

  private static String decode(Context c, String name) throws Exception {
    Bitmap bmp;
    try (InputStream in = c.getAssets().open(name)) {
      bmp = BitmapFactory.decodeStream(in);
    }
    assertNotNull(name, bmp);
    BarcodeScanner scanner =
        BarcodeScanning.getClient(
            new BarcodeScannerOptions.Builder().setBarcodeFormats(Barcode.FORMAT_QR_CODE).build());
    try {
      List<Barcode> codes = Tasks.await(scanner.process(InputImage.fromBitmap(bmp, 0)), 30, TimeUnit.SECONDS);
      return codes.isEmpty() ? null : codes.get(0).getRawValue();
    } finally {
      scanner.close();
    }
  }

  @Test
  public void photosOfTheServerCodeFillTheSetup() throws Exception {
    Context c = InstrumentationRegistry.getInstrumentation().getContext();
    String want = asset(c, "setup-qr.txt");
    for (String name : new String[] {"qr-straight.jpg", "qr-angled.jpg", "qr-hard.jpg"}) {
      String got = decode(c, name);
      assertEquals(name, want, got);
      SetupQr q = SetupQr.parse(got);
      assertEquals(name, "https://rehber.ornek.org:8443", q.baseUrl);
      assertEquals(name, 127, q.token.length());
      assertTrue(name, q.letsEncryptRoot);
    }
  }
}
