# Güvenlik ilkesi

> **Taslak, ekip onaylamadı.** Aşağıdaki yol ve süreler öneridir. Ekip onaylayıp bu notu kaldırana kadar geçerli değildir.

Rehber bir öğrenci projesidir ve satılmaz. Görmeyen birinin kolunda çalışması için tasarlandı; acil çağrı yapabilir. Güvenlik açığı bu yüzden önemlidir.

## Açık nasıl bildirilir?

**Öneri: GitHub'ın özel güvenlik bildirimi.** Deponun güvenlik bildirimleri (Advisories) sayfasındaki "Report a vulnerability" düğmesi. Bildirimi yalnız ekip görür, kimsenin e-postası yayımlanmaz.

Ekibin yapacağı: depo ayarlarında "Advanced Security" altından "Private vulnerability reporting" seçeneğini açmak. Açılmadan bu yol çalışmaz. GitHub bu özelliği herkese açık depolar için anlatır ([GitHub belgesi](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/configuring-private-vulnerability-reporting-for-a-repository)).

Lütfen açığı herkese açık bir "Issue" olarak yazmayın. Bildirimde şunlar yeter: hangi parça (saat, telefon uygulaması, sunucu), hangi sürüm ("Sürümün ne?" diye sorulabilir), sorunu gösteren adımlar. Gerçek parola, belirteç ya da başkasının verisini göndermeyin.

## Ne zaman cevap verilir? (öneri)

| Ne | Süre |
|---|---|
| "Aldık" cevabı | 7 gün |
| Durum bilgisi, sorun çözülene kadar | 14 günde bir |
| Düzeltme hedefi | 90 gün; acil çağrıyı, düşme uyarısını ya da belirteci etkileyen açık öne alınır |

90 gün, [EN 303 645](https://www.etsi.org/deliver/etsi_en/303600_303699/303645/03.01.03_60/en_303645v030103p.pdf) belgesinin yazılım için andığı alışılmış süredir. İlk iki süre okul döneminde tutulabilecek kadar uzun seçildi; ekip tutamayacağı süreyi yazmamalıdır. Bildirimi kimin okuyacağı da belirlenmelidir.

## Kullandığımız yazılımlar nasıl izlenir? (öneri)

**Ne zaman:** ayda bir, ayrıca her yeni sürümden ve her sunumdan önce. **Kim:** ⟦DOLDUR: ekipten bir kişi⟧

| Parça | Sürümü nerede yazar | Açıklar nereden bakılır |
|---|---|---|
| Sunucunun Python paketleri | `services/ocr/requirements.txt`, `services/ocr/Dockerfile` (Piper) | [OSV, PyPI listesi](https://osv.dev/list?ecosystem=PyPI) |
| Sunucunun Debian paketleri (Tesseract, ffmpeg, espeak-ng) | `services/ocr/Dockerfile` | [Debian güvenlik izleyicisi](https://security-tracker.debian.org/tracker/source-package/tesseract), "bookworm" sütunu |
| Caddy (internete açık olan parça) | `services/ocr/compose.yaml` | [Caddy duyuruları](https://github.com/caddyserver/caddy/security/advisories) |
| Ollama | sunucuda kurulu sürüm | [Ollama duyuruları](https://github.com/ollama/ollama/security/advisories). Sayfa 26 Aralık 2026'da boştu; bu "açık yok" demek değildir, OSV'ye de bakılır |
| Saatin çekirdeği (Arduino-ESP32 ve içindeki ESP-IDF) | `scripts/firmware/build_poc.sh` | [Arduino-ESP32](https://github.com/espressif/arduino-esp32/security/advisories) ve [ESP-IDF](https://github.com/espressif/esp-idf/security/advisories) duyuruları |
| Telefon uygulamasının kitaplıkları | `apps/android/build.gradle`, `apps/android/app/build.gradle` | [OSV, Maven listesi](https://osv.dev/list?ecosystem=Maven) |

**Nasıl:** Son bakıştan sonraki duyurular okunur ve üç soru sorulur. Bizim sürümümüz etkileniyor mu? Açık olan parçayı kullanıyor muyuz? Düzeltilmiş sürüm var mı? İlk ikisi "evet" ise sürüm yükseltilir, testler çalıştırılır ve saat için yeni yazılım hazırlanır. Açık çıkmasa da tarih, bakan kişi ve sonuç bu bölümün altına bir satır yazılır.

**Bakış kaydı:** Düzenli tarama daha başlamadı. 26 Aralık 2026'da yalnız bir duyuru örnek olarak incelendi: [ESP-IDF'in DNS açığı](https://github.com/espressif/esp-idf/security/advisories/GHSA-ch63-jxm5-vmvf). Kullandığımız ESP-IDF 5.5.5 etkilenen sürümlerdendir. Açık için `CONFIG_LWIP_DNS_MAX_HOST_IP` en az 2 olmalı; bizim çekirdekte iki yonga için de 1. Bu yüzden saat etkilenmiyor. Öteki duyurular incelenmedi.

## Destek süresi (öneri)

**Öneri: son sürüm için, projenin yarışma takvimi bitene kadar; takvim bitince süre yeniden kararlaştırılır.** Bitiş günü ekip karar verince buraya tarih olarak yazılır: ⟦DOLDUR: tarih⟧

Neden daha uzun değil? Proje bir öğrenci ekibinindir; mezuniyetten sonra bakacak kişi belli değildir. Tutulamayacak bir söz, sözsüzlükten kötüdür. Saat bir kullanıcıya verilirse süre en az onun kullanacağı süre kadar olmalı ya da saat geri alınmalıdır.

| Sürüm | Destek önerisi |
|---|---|
| v13 modüllü saat | Güvenlik düzeltmesi, kablosuz güncellemeyle (kartta denenmedi) |
| v82 ve v85 prototipleri (ESP32-CAM) | Kablosuz güncellenemez; yalnız ekibin elinde, masada kullanılır |
| v14 anakart | Üretilmedi |
| Sunucu ve telefon uygulaması | Yalnız son sürüm |

## Bilinen eksikler

Saat eline geçen biri, içindeki Wi-Fi parolasını ve belirteci kabloyla okuyabilir. Saat kaybolursa sunucunun belirtecini ve evin Wi-Fi parolasını değiştirin. Bütün liste: [EN 303 645 karşılaştırması](docs/verification/EN303645.md).
