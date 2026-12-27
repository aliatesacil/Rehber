# Deney A sonucu için cümle kalıpları

**Bu belgede ölçüm yok.** `⟦…⟧` yerlerine yalnız `deney_analiz.py a` çıktısındaki sayılar yazılır. Kalıplar ölçümden önce, 21 Aralık 2026'da yazıldı; böylece sonucu gördükten sonra ölçütü ya da dili değiştirmemiş oluruz.

Nasıl kullanılır:
1. Analizi çalıştırın. Aşağıdaki karar tablosundan **tek** satır seçin.
2. O satırın kalıbını kopyalayın, sayıları doldurun, cümleyi kendi sözünüzle düzeltin.
3. Özeti hem [PROJE_RAPORU.md](PROJE_RAPORU.md) hem [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) içinde aynı yapın. Özet 150–250 kelimede kalmalı.
4. İkinci bir kişi her sayıyı analiz çıktısıyla karşılaştırsın.

## 1. Hangi kalıp?

Ölçütler [DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md) A.9'da ölçümden önce sabitlendi. **Ö1:** çift okuyucu yanlış söylemeyi yalnız modele göre azaltır (b > c ve kesin McNemar p < 0,025). **Ö2:** model doğru okuduğunda çift okuyucu değerlerin en az %90'ını söyler (Wilson alt sınırı ≥ %90).

| Ö1 | Ö2 | Kalıp |
|---|---|---|
| karşılandı | karşılandı | **A — olumlu** |
| karşılandı | sınırda ya da karşılanmadı | **B — güvenli ama fazla susuyor** |
| karşılanmadı, model az yanlış yaptı (b + c < 7) | herhangi | **C — fark gösterilemedi** |
| karşılanmadı, b + c en az 7 | herhangi | **D — olumsuz** |
| yalnız Yol 1 ölçüldü | — | **E — yalnız OCR** |
| Deney A yapılamadı | — | **F — yapılmadı** |

**Bu üç kural her kalıpta uygulanır (27 Aralık'ta, ölçümden önce eklendi):**

- **Sıfır yanlış çıkarsa** "%0" tek başına yazılmaz: "0/⟦n⟧ yanlış; kesin %95 üst sınır %⟦⟧" yazılır. Duyarlılık formülüne o ya da e olarak 0 değil, bu üst sınır konur. Kalıp E'nin özet cümlesinde de %⟦o⟧ yerine üst sınır yazılır.
- **Ö2'nin sonucu C ve D'de de yazılır:** "Model doğru okuduğunda çift okuyucu değerlerin %⟦bedel⟧'ini söyledi (Wilson alt sınırı %⟦⟧); %90 ölçütü ⟦karşılandı / sınırda kaldı / karşılanmadı⟧."
- **Fotoğraf ve ürün düzeyi çelişirse** (analizin 9. bölümü söyler) iki sonuç birlikte yazılır: "Fark fotoğraf düzeyinde anlamlıydı (p = ⟦⟧), ürün düzeyinde anlamlı değildi (⟦⟧ ürün lehte, ⟦⟧ aleyhte; p = ⟦⟧)." Tek başına "azaltır" denmez.

Düzenek adı her kalıpta doğru yazılır: `⟦masa düzeneğindeki kamera kartıyla / 1. prototiple⟧`. Masa düzeneği "prototip" diye yazılmaz.

## 2. Özet cümlesi (en çok 40 kelime)

- **A:** Gerçek ⟦ürün sayısı⟧ üründen ⟦düzenek⟧ çekilen ⟦foto sayısı⟧ fotoğrafta yalnız model kritik değerlerin %⟦YS2⟧'sini, çift okuyucu %⟦YS3⟧'ünü yanlış söyledi; modelin doğru okuduğu değerlerin %⟦bedel⟧'i söylenmeye devam etti.
- **B:** Gerçek ⟦foto sayısı⟧ fotoğrafta çift okuyucu yanlış söylemeyi %⟦YS2⟧'den %⟦YS3⟧'e indirdi; ancak modelin doğru okuduğu değerlerin yalnız %⟦bedel⟧'ini söyledi ve %90 hedefini karşılamadı.
- **C:** Gerçek ⟦foto sayısı⟧ fotoğrafta yalnız model ⟦YS2 sayısı⟧, çift okuyucu ⟦YS3 sayısı⟧ yanlış değer söyledi (toplam ⟦N⟧ değer); bu örneklemde iki yol arasında anlamlı bir fark gösterilemedi.
- **D:** Gerçek ⟦foto sayısı⟧ fotoğrafta çift okuyucu yanlış söylemeyi anlamlı biçimde azaltmadı (%⟦YS2⟧ ve %⟦YS3⟧); hesaplamalı sonuç gerçek fotoğrafta doğrulanmadı.
- **E:** Gerçek ⟦foto sayısı⟧ fotoğrafta yazı tanıma motoru çıkardığı değerlerin %⟦o⟧'sini yanlış okudu; bu oran, çift okuyucunun en kötü durum riskinin ölçülmüş üst sınırıdır.
- **F:** Cümle eklenmez. Yer tutucu silinir ve özetin son cümlesi "hesaplamalı ölçümler" ifadesini korur.

Deney B yapıldıysa ayrı kısa cümle: "⟦Prototip / Kamera kartı⟧ ⟦ölçü⟧ ⟦değer ± SS⟧ olarak ölçüldü." Yapılmadıysa yazılmaz.

## 3. Bulgular bölümü

**Her durumda ilk paragraf:**

> Deney A'da ⟦ürün sayısı⟧ gerçek ürün, ⟦ışık düzeyleri⟧ ve ⟦açılar⟧ koşullarında ⟦düzenek⟧ çekildi. Toplam ⟦foto sayısı⟧ fotoğraf ve ⟦N⟧ değer-fotoğraf gözlemi elde edildi. Altın standartta iki yazarın ilk uyuşması %⟦uyuşma⟧ oldu. ⟦Atılan fotoğraf sayısı⟧ fotoğraf ⟦neden⟧ nedeniyle analiz dışında kaldı. Sonuçlar Tablo 8'dedir. Ayrıca yalnız model ⟦k⟧, çift okuyucu ⟦k⟧ fotoğrafta üründe hiç yazmayan bir değer söyledi (analizin 1b bölümü).

**A — olumlu**

> Yalnız model ⟦k2⟧/⟦N⟧ (%⟦⟧; %95 GA ⟦⟧), çift okuyucu ⟦k3⟧/⟦N⟧ (%⟦⟧; %95 GA ⟦⟧; kesin üst sınır %⟦⟧) yanlış değer söyledi. Eşleştirilmiş karşılaştırmada fark anlamlıydı (b = ⟦⟧, c = ⟦⟧, kesin McNemar p = ⟦⟧). Model doğru okuduğunda çift okuyucu değerlerin %⟦bedel⟧'ini söyledi (Wilson alt sınırı %⟦⟧). İki ön ölçüt de karşılandı.

**B — güvenli ama fazla susuyor**

> Çift okuyucu yanlış söylemeyi ⟦k2⟧/⟦N⟧'den ⟦k3⟧/⟦N⟧'e indirdi (b = ⟦⟧, c = ⟦⟧, p = ⟦⟧). Buna karşılık modelin doğru okuduğu değerlerin %⟦bedel⟧'ini söyledi; %90 ölçütü karşılanmadı. Susmaların çoğu ⟦koşul: ör. 50 lüks ve 40°⟧ koşulunda ve ⟦değer türü⟧ değerlerinde toplandı.

**C — fark gösterilemedi**

> Yalnız model ⟦k2⟧, çift okuyucu ⟦k3⟧ yanlış değer söyledi. Uyumsuz eş sayısı ⟦b + c⟧ olduğu için kesin McNemar testiyle anlamlı fark göstermek mümkün değildi (en az 7 gerekirdi). Bu sonuç çift okuyucunun gereksiz olduğunu göstermez; bu ürünlerde modelin beklenenden az yanlış yaptığını gösterir. Çift okuyucunun yanlış söyleme oranının kesin %95 üst sınırı %⟦⟧'dir.

**D — olumsuz**

> Çift okuyucu yanlış söylemeyi ⟦azalttı ama fark anlamlı değildi / azaltmadı / artırdı⟧ (yalnız model ⟦k2⟧/⟦N⟧, çift okuyucu ⟦k3⟧/⟦N⟧; b = ⟦⟧, c = ⟦⟧, p = ⟦⟧). Sese ulaşan ⟦k3⟧ yanlışın ⟦⟧ tanesinde iki okuyucu aynı hatayı yaptı. En sık neden ⟦neden: ör. birden çok doz yazan kutular⟧ oldu.

**E — yalnız OCR**

> Yerel görsel dil modeli ⟦neden⟧ nedeniyle çalıştırılamadı; yalnız yazı tanıma yolu ölçüldü. Motor ⟦çıkarılan⟧/⟦N⟧ değer çıkardı ve bunların ⟦yanlış⟧ tanesi yanlıştı (%⟦o⟧; %95 üst sınır %⟦⟧). Tablo 8'de diğer iki yol "yapılmadı" olarak verilmiştir.

**F — yapılmadı**

> Deney A başvuru tarihine kadar yapılamadı. Protokolü ve geçme ölçütleri hazırdır. Bu nedenle H1 yalnız sentetik görüntülerle sınanmıştır.

## 4. Tartışma bölümü

- **A:** Gerçek fotoğraflar hesaplamalı sonucun yönünü destekledi. "100 kat" iddiası bu örneklemle sınanamaz; o iddia hesaplamalı deneye aittir. Ölçülen model hata oranı (e = %⟦⟧) ve OCR hata oranı (o = %⟦⟧) duyarlılık formülüne konunca en kötü durum riski %⟦e·p + min(e, o)⟧ olur.
- **B:** Güvenlik hedefi sağlandı, kullanışlılık hedefi sağlanmadı. Kullanıcı daha sık yeniden çekmek zorunda kalır. İlk iyileştirme adayı ⟦ışık / mercek / OCR ön işlemesi⟧ olmalıdır.
- **C:** Örneklem, modelin hata oranı düşük olduğunda farkı göstermeye yetmedi. Daha çok ve daha zor ürünle yinelenmelidir. H1 için dayanak hesaplamalı deney olarak kalır.
- **D:** Hesaplamalı deneyde model hataları benzetilmişti; gerçek hatalar farklı dağıldı. Bu, H1'i gerçek fotoğrafta **desteklemez** ve raporun başlıca sonucu olarak yazılır. Özet, H1 paragrafı ve Öneriler buna göre değiştirilir.
- **E:** En kötü durum riski OCR hata oranını aşamaz; gerçek fotoğrafta bu sınır artık ölçülmüştür. Modelin kendi hatası ölçülmemiştir.
- **F:** Sınırlılıklar (i) ve (ii) olduğu gibi kalır; "Deney A … tasarlanmıştır" cümlesi korunur.

**Ölçüldüyse her durumda ekleyin:** Ölçülen OCR hata oranı sentetik verideki orandan (%0,24–1,07) ⟦büyük / küçük⟧ çıktı. Fotoğraflar sabit düzenekte çekildi; bilekten, görmeden çekimi temsil etmez.

## 5. Görseller: hazır satırlar

Rapor boş yerlerle 19 sayfa, sınır 20. 27 Aralık'ta uydurma değerlerle yeniden denendi: bütün sonuçlar, bir fotoğraf ve iki grafik **aşağıdaki boyutlarla 20 sayfaya sığıyor**; son sayfanın yaklaşık üçte biri boş kalıyor. Boyut yazılmaz ya da fotoğraf şeklin altına konursa 21 sayfa olabilir. Görsel dosyaları `sekiller/` klasörüne konur.

**Şekil 3'ün görsel satırı yerine** (fotoğraf yanda durur; dik çekin):

```
![Şekil 3](sekiller/sekil_prototipler.png){9.5cm} ![1. prototip](sekiller/foto_prototip.jpg){5.2cm}
```

Şekil 3'ün yazısının sonuna eklenir: "(e) Basılan ve toplanan 1. prototip." Masa düzeneğiyse: "(e) Deney A'nın masa düzeneği."

**Tablo 8'in altına** (`deney_analiz.py a --out KLASÖR` üretir):

```
![Isı haritası](sekiller/deney_a_isi_yanlis.png)

**Şekil 8.** Deney A: ışık ve açıya göre yanlış söyleme oranı.
```

**Tablo 9'un altına** (`deney_analiz.py c --out KLASÖR` üretir):

```
![Deney C](sekiller/deney_c_model_olcum.png){9cm}

**Şekil 9.** Deney C: bilek fantomunda ölçülen basınç ile modelin karşılaştırması.
```

- Her şekli metinde de anın: "… (Şekil 8)". Şekil 8 konmazsa Şekil 9, "Şekil 8" olur.
- Fotoğraf JPG olsun (HEIC değil). Üretici onu dik çevirir, küçültür ve içindeki konum bilgisini siler. **Yüz, okul adı ve arka plandaki belgeler silinmez;** onlara siz bakın.
- Yine 21 sayfa çıkarsa önce Deney C grafiğini 7 cm yapın, sonra tartışma paragraflarını kısaltın.

## 6. Yazılmayacak cümleler

- "Cihaz %100 güvenli" ya da "hiç yanlış söylemez" (0 hata çıksa bile üst sınır yazılır).
- "100 kat azalma gerçek fotoğrafta kanıtlandı."
- "Prototip okudu" (masa düzeneği kullanıldıysa).
- Ö1 ya da Ö2 karşılanmadıysa "kısmen başarılı" gibi yumuşatmalar; hangi ölçütün karşılanmadığı açıkça yazılır.
