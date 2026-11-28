# REHBER Android uygulamaları

Bu klasör, tek Gradle ağacında iki Android modülünü tutar:

| Modül | Paket | Sürüm | Amaç |
|---|---|---|---|
| `app` | `org.rehber.bileklik` | `0.4-cellular-setup-prototype` | ESP32 tabanlı bileklik uygulaması: BLE bağlantısı, rota, OCR ve hücresel ayar ekranları |
| `u575-private` | `org.rehber.bileklik.u575private` | `0.5-u575-private-usb-prototype` | STM32U575 USB CDC özel prototipi: rota aktarımı ve USB cihaz profili |

## Derleme ve test

```sh
cd apps/android
./gradlew testDebugUnitTest lintDebug assembleDebug
```

Çıktılar:

- `app/build/outputs/apk/debug/app-debug.apk`
- `u575-private/build/outputs/apk/debug/u575-private-debug.apk`

JDK 17 veya uyumlu JDK 21, Android SDK 35 ve Gradle 8.9 gerekir. SDK yolu `local.properties` veya Android Studio tarafından belirlenir; `local.properties` git'e eklenmez.

## Kaynaklar

- Eski ESP32 uygulaması: `archive/android-esp32-0.4/`
- Ayrı U575 teslim kopyası: `apps/android-u575-private-delivery/`
- Protokol: `docs/architecture/PROTOKOL.md`
- Kurulum: `docs/guides/KURULUM.md`

`u575-private` yalnız özel kurum içi prototipte kullanılan `1209:0001` USB kimliğini kabul eder; bu kimlik üretilen veya dağıtılan ürünlerde kullanılamaz.
