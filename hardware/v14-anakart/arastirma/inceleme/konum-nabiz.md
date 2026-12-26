# Konum ve nabız bölümü: bağımsız şema ve yazılım incelemesi

25 Aralık 2026. Çizimi yapmayan ayrı bir inceleyici üretici belgelerine karşı baktı. Kart yok, hiçbir şey ölçülmedi; "hesap" yazanlar kaba hesaptır.

**Kartı bozan ya da çalışmaz kılan hata bulunmadı.** Dört risk bulundu:

| Risk | Kanıt | Ne yapıldı |
|---|---|---|
| Ses çalarken nabız kartının teli de hareket algılayıcısının hattına katılıyor; 4,7 kΩ ile yükselme ≈0,5 µs, sınır 0,3 µs | NTZD3154N s. 2; MAX30101 s. 4–5 | **Düzeltildi:** R40 ve R41 2,2 kΩ. Q3'ün en kötü sığasında pay azdır; ilk kartta ölçülmeli |
| Uyuyan alıcı kendiliğinden uyanırsa yazılım fark etmiyor, 13,8 mA çekmeye devam eder | u-blox arayüz belgesi s. 117; veri sayfası Tablo 15 | **Düzeltildi:** `GnssReceiver.h` ses duyunca yeniden uyutur; testi var |
| J9'da ortadaki iki pedin yazısı yok; ters bağlanırsa nabız kartı bozulabilir | kart çizimi | **Yazıya yer yok.** README'de tel tablosu ve "pil takmadan önce ölç" uyarısı |
| Anten ucunun altında In2 katmanı toprak değil, 3,3 V idi; geçiş süzgecin girişine 0,2 mm | tümleştirme kılavuzu s. 81 | Toprak adası **uzatıldı**. 0,2 mm kaldı: yer yok; Wi-Fi'nin bastırılması ölçülmeli |

## Belgeye karşı tutanlar

- U10'un 18 bacağı, TXD/RXD yönleri; V_BCKP boş kalabilir (besleme kesilince uydu bilgisi silinir).
- Uyutma iletisi (süre 0, backup + force, RXD ile uyanma) ve 0xFF ile uyandırma.
- FL1'in bacakları; U11'in bacakları, aynası ve kutbu.
- MAX30101'in bacak sırası, 1,8 V ve ışık gerilimi, 3,3 V'a çekilen hat, 0x57 adresi.
- J9 ile J20 sırası birebir; alt yüzdeki U10 doğru aynalanmış.

## Bakılamayanlar

- MAX30101'in güncel belgesi açılmadı; 2016 sürümü kullanıldı.
- Fabrikanın parça dönüş açıları (U11, FL1, D2).
- Hat yükselme süresi, süzgecin karttaki başarımı, anten eşlemesi: ölçüm ister.
