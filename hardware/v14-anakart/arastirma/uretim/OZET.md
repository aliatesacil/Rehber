# Üretim ve bedel (25 Aralık 2026'da okundu)

Bütün fiyatlar bugün okundu. "Okundu" = yayımlanan sayfada, belgede ya da hesaplayıcıda görüldü. "Tahmin" = benim varsayımım.
Kur: TCMB 24.12.2026, döviz satış 51,5072 TL/$ ve 55,0325 TL/€. Hiçbir yere dosya yüklenmedi, sepet ya da hesap açılmadı.

## Sonuç

1. **Kart JLCPCB'de yalnız Standard dizgiye girer.** ESP32-S3-WROOM-1-N16R8, LSM6DS3TR-C/BMI270 ve MSM261DHP006 parça sayfalarında "yalnız Standard" yazıyor. FPC konnektörü, şarj, regülatör, yükselteç ve titreşim sürücüsü ikisine de uygun.
2. **Örnek sipariş (5 kart, 2'si dizili), TL, her şey dahil:**

| Yol | Düşük | Beklenen | Yüksek | Kart başına (beklenen) |
|---|---|---|---|---|
| A. JLCPCB Standard, kendi adına ithalat | 14.507 | 20.468 | 31.899 | 10.234 |
| B. Türkiye'deki JLC tabanlı satıcı (dizgi bedeli **tahmin**) | 9.301 | 13.416 | 16.873 | 6.708 |
| C. JLCPCB Economic + üç parça elde lehim, kendi adına ithalat | 11.172 | 15.802 | 25.317 | 7.901 |
| D. PCBWay (Çin), kendi adına ithalat | 17.068 | 21.052 | 32.548 | 10.526 |

   A, C ve D'nin beklenen siparişi tek başına 15.000 TL saat sınırını aşıyor; yalnız B altında kalıyor. B yolunda dizgi fiyatı sitelerde yalnız dosya yüklenince çıkıyor; görülmeden kesin sayılmamalı.
3. **Kendi adına ithalatın sabit masrafı yaklaşık 8.711 TL** (damga vergisi ve KDV'si 1.927 + DHL terminal 2.800 + müşavir 3.984). Kart ne kadar ucuz olursa olsun değişmiyor. Türkiye'deki satıcılarda bu kalem fiyatın içinde.
4. **Beşi de dizilirse** kart başına bedel düşüyor: B yolunda yaklaşık 3.430 TL, A yolunda 4.668 TL (hesap, aynı varsayımlar).
5. **Süre:** Bugün sipariş verilse dizili kart 4 Ocak 2027'den (proje notlarındaki son başvuru günü) önce gelmez (JLC: 3-4 gün kart + en az 4 gün dizgi + 3-5 iş günü DHL + gümrük). PCBWay Türkiye boş kart için 25.01.2027 gösteriyor.

## 1. Çizimde uyulacak sınırlar

| Kural | Sınır | Öneri |
|---|---|---|
| Parça gövdesi - kart kenarı | **≥2,5 mm** (JLC dizgi şartı) | 45 x 36 mm kartta 40 x 31 mm kullanılabilir alan kalır; USB-C ve anten için JLC'ye sorulmalı |
| İz / boşluk | 0,09 / 0,09 mm | 0,127 mm (3,0-3,5 mil sipariş tutarına %20 ekliyor) |
| Geçiş (ücretsiz en küçük) | 0,30 mm delik, 0,40 mm ped | 0,30 / 0,45 mm |
| Daha küçük geçiş | 0,25/0,35 mm | toplam 18,80 $ yerine 55,48 $ (ENIG) |
| Delik-delik, geçiş-iz, ped-iz | 0,20 / 0,20 / 0,10 mm | |
| Bakır - frezeli kenar | 0,20 mm | 0,30 mm |
| Bakır - V-kesim | 0,40 mm | 1,0 mm |
| Parça - V-kesim çizgisi | 1,0 mm, uzun/hassas parça 2,0 mm | |
| Maske köprüsü | 0,10 mm (yeşil), 0,13 mm (siyah, beyaz) | |
| Ped içi geçiş | **kullanma** | Epoksi dolgu 24.12.2026'dan beri 2 ve 4 katmanda askıda; bakır macun +332 $ |
| Ayak izi | IPC-7351B orta ya da düşük yoğunluk | yüksek yoğunluk desteklenmiyor |
| Dış ölçü / kalınlık toleransı | ±0,20 mm / ±%10 | |

PCBWay: iz/boşluk 0,10 mm, delik ≥0,15 mm, halka 0,15 mm, maske köprüsü 0,10 mm, iz-kenar 0,25 mm, en küçük kart 3 x 3 mm. 4 katman dizilimini sayfada yayımlamıyor.

## 2. Dizilim ve iz genişliği (JLCPCB'nin kendi hesaplayıcısı)

| Dizilim | L1-L2 | Çekirdek | Bitmiş | 50 Ω | 90 Ω çift, aralık 0,15 mm |
|---|---|---|---|---|---|
| **JLC04101H-7628** (1,0 mm, standart, ücretsiz) | 0,2104 mm, εr 4,4 | 0,5 mm, εr 4,48 | 1,02 mm ±%10 | **0,3586 mm** | **0,2474 mm** |
| JLC04081H-7628 (0,8 mm, standart) | 0,2104 mm, εr 4,4 | 0,25 mm, εr 4,23 | 0,77 ±0,10 mm | 0,3586 mm | 0,2474 mm |
| JLC04101H-3313 / JLC04081H-3313 | 0,0994 mm, εr 4,1 | 0,7 / 0,5 mm | 1,00 / 0,80 mm | 0,1509 mm | 0,1356 mm |
| JLC04101H-1080 / JLC04081H-1080 | 0,0764 mm, εr 3,91 | 0,7 / 0,55 mm | 0,95 / 0,80 mm | 0,1072 mm | 0,1064 mm |

- Koşul: L1'de, L2 toprağına göre, lehim maskeli, eşdüzlemsiz. Dış bakır 0,035 mm, iç bakır 0,0152 mm. 7628'de 0,127 mm aralıkla 90 Ω için 0,2187 mm.
- Kendi alan çözümüm 7628'de 50 Ω için 0,342 mm verdi (fark %5). Çizimde JLC sayısı kullanılmalı.
- Empedans denetimi istenirse +34,13 $; istenmezse bedel yok. Modülün anteni üstünde olduğu için kartta 50 Ω hat gerekmiyor; 90 Ω yalnız USB çifti için.

## 3. Dizgi

| | Economic | Standard |
|---|---|---|
| Kart | 0,8-1,6 mm; 2, 4, 6 katman | sınır yok |
| 4 katman 1,0 mm | yalnız yeşil + HASL | hepsi |
| 4 katman 0,8 mm | listede yok | olur |
| Ölçü | ≥10 x 10 mm | kart ya da panel ≥70 x 70 mm |
| Yüz / adet | tek / 2-50 | tek, çift / 2-80.000 |
| Ray ve fiducial | gerekmez | gerekli: 5 mm ray, 2 mm delik, 1 mm fiducial |
| Kurulum | 8,18 $ | 25,56 $ (çift yüz 51,12 $) |
| Şablon | 1,53 $ | 8,21 $ |
| Çeşit ücreti | 3,07 $ / extended; basic ve preferred 0 | 1,53 $ / her çeşit |
| Lehim noktası | 0,0016 $ | 0,0016 $ |
| Elle lehim | 0,0164 $/nokta + 3,58 $/sipariş | aynı |
| X-ray (BGA, QFN, bacaksız) | 1,64 $/parça (1-10), 0,82 $ (11-50) | aynı |
| Kalıp | - | 16,42 $ (1-29 adet; ne zaman alındığı yazmıyor) |

- **5 karttan 2'si dizilebilir:** JLC şartları bu örneği açıkça veriyor. Economic'te kalan üç kart fırından geçip lehimlenmiş gelebilir.
- 70 x 70 mm'den küçük kartta rayı JLC kendisi de ekliyor; bunun ücreti okunmadı. Örnekte 17 mm raylı 70 x 79 mm panel kullanıldı.
- JLC çalışma testi yapmıyor, lehim verimi sözü %95'in üstü. İki kart dizdirmek bu yüzden de doğru.
- PCBWay dizgi: 2 kart, 60 SMD, 5 QFN, 27 çeşit için 88 $ (kart ve parça hariç), sipariş indirimi 30 $.

## 4. Kart ve kargo fiyatları (45 x 36 mm, 4 katman, 5 adet)

- JLCPCB, panelsiz 1,0 mm: OSP 2,00 $, kurşunsuz HASL 7,10 $, ENIG 18,80 $.
- JLCPCB, raylı tekli panel: OSP 28,50 $, kurşunsuz HASL 33,60 $, ENIG 45,70 $ (25 $ panel ücreti içinde). ENIG farkı 12,10 $, KDV'yle yaklaşık 748 TL.
- PCBWay (Çin): ENIG 62,04 $.
- JLCPCB kargo: DHL 22,23 $ (3-5 iş günü), FedEx 24,85 $ (5-7), 0,14-0,47 kg arasında aynı. E-POST 10,02-19,37 $ (20-28 gün, en çok 1,5 kg ve 150 $).
- PCBWay kargo: 5 boş kartta DHL 40,42 $, FedEx 25,70 $ (gönderi ağırlığı not edilmedi); dizgi siparişinde 0,5 kg için DHL 51,62 $. DHL Türkiye liste fiyatı Çin'den 0,5 kg 158,36 € (yakıt hariç).

## 5. Gümrük (bugün geçerli)

- **Muafiyet yok.** 30 € muafiyeti 6 Şubat 2026'da kalktı (Karar 10813, RG 7.1.2026/33130). %30/%60 maktu vergi artık yalnız ilaç ve gıda takviyesi için; elektronik karta uygulanmıyor.
- **1.500 €'ya kadar kişisel gönderi:** detaylı beyan (BS20), genel vergi oranları. Kargo şirketi beyanı temsilci olarak verebilir. DHL'in bir sayfası müşavir gerektiğini, müşteri tablosu "DHL/DGF" yaptığını yazıyor; ikisi uyuşmuyor.
- **Öğrenci istisnası (MODEL kodu), Genelge 2026/4:** gönderi başına navlun dahil 30 € (1.650,98 TL), ayda 5 gönderi, öğrenci belgesi + kurum yazısı + T.C. Kimlik No. Boş baskı devre kartı ve elektronik parça adıyla sayılıyor, **dizili kart sayılmıyor**. JLC boş kart: kurşunsuz HASL + DHL 27,45 €, + E-POST 16,02 €; ENIG + DHL 38,40 € (aşıyor).
- **Oranlar (satıcı aracından, bağlayıcı değil):** 8517.62 %0, 8517.79 %5, 8537 %2,1; KDV %20. 8534 (boş kart) oranı okunamadı. İlave gümrük vergisi listesinde 8517, 8534, 8537 yok.
- **Sabit kalemler:** gümrük beyannamesi damga vergisi 1.605,80 TL; DHL terminal 2.800 TL (KDV dahil); müşavir asgari 3.320 TL + KDV; depolama 55 €/gün (ilk günden sonra).
- **Depodaki notla karşılaştırma:** `hardware/v12-hissedilmez/SIPARIS_LISTESI.md` notu doğru. Eksikleri: 30 € üstü yol, terminal ücreti, damga vergisi, müşavir, T.C. Kimlik No, boş PCB'nin açıkça sayılması.

## 6. Türkiye'de yayımlanan fiyatlar (gümrük dahil)

| Firma | 5 kart, 4 katman, 1,0 mm | Süre | Dizgi |
|---|---|---|---|
| Elektromall | kurşunlu HASL 1.126,51 TL; kurşunsuz 2.073,52 TL; ENIG 3.234,07 TL; 79 x 70 panel kurşunsuz 2.618,21 TL, ENIG 3.831,37 TL | 10-20 gün | 2-5 kart, fiyat dosya yüklenince |
| SpiFab | 24,99 $ + KDV + 250 TL kargo (HASL; kurşunsuz +5 $) | 2-3 hafta | 2 ya da 5 kart, fiyat dosya yüklenince |
| PCBWay Türkiye | kurşunlu 3.355,38 TL; kurşunsuz 3.810,12 TL (havale) | 21-30 gün | teklifle |

Yerli dizgi firmaları (dizgi.tr, dizgihizmeti.com, odasmt.com) prototip fiyatı yayımlamıyor.

## 7. Örnek hesabın kalemleri (A yolu, $)

| Kalem | Düşük | Beklenen | Yüksek | Durum |
|---|---|---|---|---|
| Kart, 5 panel | 28,50 | 33,60 | 45,70 | okundu (OSP / kurşunsuz HASL / ENIG) |
| Kurulum + şablon | 33,77 | 33,77 | 33,77 | okundu |
| 27 çeşit x 1,53 | 41,31 | 41,31 | 41,31 | okundu |
| Kalıp, saklama | 0 | 16,42 | 26,28 | tutar okundu, koşulu tahmin |
| X-ray 2 / 8 / 10 parça | 3,28 | 13,12 | 16,40 | birim okundu, adet tahmin |
| Paket, onay | 0,50 | 0,95 | 0,95 | okundu |
| Lehim noktası, elle lehim | 0,64 | 0,81 | 5,03 | birim okundu, adet tahmin |
| Parça 2 x 14 | 28,00 | 28,00 | 35,00 | görevde verildi; yüksekte %25 fire tahmin |
| DHL | 22,23 | 22,23 | 22,23 | okundu |
| **Toplam $** | **158,23** | **190,21** | **226,67** | |

TL kısmı (düşük / beklenen / yüksek): mal+navlun 8.150 / 9.797 / 11.675; gümrük vergisi 0 / 0 / 584; KDV 1.951 / 2.281 / 2.862; damga 1.606 / 1.606 / 2.053 (yüksek = 2027 tahmini); terminal 2.800 / 2.800 / 3.579; müşavir 0 / 3.984 / 5.093; depolama 0 / 0 / 6.054 (2 gün, tahmin).
Düşük değer, beyanı müşavirsiz takip etmeyi varsayar; bunun fiilen olup olmadığı doğrulanmadı.

B yolu = okunan panel fiyatı (2.618,21 ya da 3.831,37 TL) + JLC dizgi listesi x 1,00 / 1,30 / 1,36 x KDV. Çarpan, Elektromall'un kart fiyatının JLC'den %26-36 yüksek olmasından geldi; **dizgi için doğrulanmadı.**

Bağımsız denetim: SpiFab'ın yayımladığı gerçek dosyada (Ağustos 2025) ardiye, ordino ve müşavir 7.500 TL tutmuş; bu hesaptaki terminal + müşavir 6.784 TL.

## 8. Kesin olmayanlar

- 2,5 mm kenar kuralının raylı panelde kart kenarından mı panel kenarından mı sayıldığı.
- JLC'nin kendi eklediği rayın ücreti; 17 mm rayın fabrikada kabulü (hesaplayıcı kabul etti).
- BS20 beyanında 1.605,80 TL damga vergisinin alınıp alınmadığı; DHL/DGF'nin beyan hizmet bedeli.
- Dizili kartın GTİP'i. Kararı gümrük verir.
- 1 Ocak 2027'de damga vergisi, müşavir tarifesi ve ithalat rejimi değişebilir; 25 Aralık'ta 2027 metinleri bulunamadı (yeniden değerleme %27,83).
- FedEx ve UPS'in Türkiye gümrük ücretleri okunamadı.
- QMI8658A, BQ24074, TPS63020, NS4168 ve SD18OB261-060'ın dizgi türüne bakılmadı.
- Teklif penceresi 3313 ve 1080'i "Economic'e uygun değil" diye işaretliyor, hesaplayıcı 0,8 mm 3313'ü standart sayıyor. Standard dizgide sonuç değişmez.

## 9. Onay isteyen işler (yapılmadı)

- Elektromall ve SpiFab'da gerçek dizgi fiyatını görmek için üretim dosyalarını yüklemek.
- JLCPCB'ye 2,5 mm kuralını, USB-C ile antenin kenarda durmasını ve ray ücretini sormak.
- DHL ya da PTT'ye MODEL kodu ve BS20 beyanının bedelini sormak.

## Kaynaklar

JLCPCB: [kart sınırları](https://jlcpcb.com/capabilities/pcb-capabilities), [dizgi sınırları](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), [dizgi fiyatı, 22.10.2026](https://jlcpcb.com/help/article/pcb-assembly-price), [dizgi şartları, 8.12.2026](https://jlcpcb.com/help/article/Terms-and-Conditions-of-JLCPCB-Assembly-Service), [ray ölçüleri, 9.9.2026](https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes), [empedans hesaplayıcısı](https://jlcpcb.com/pcb-impedance-calculator), [teklif sayfası](https://cart.jlcpcb.com/quote), [dolgu askısı](https://jlcpcb.com/news/poxy-filled-capped-service-suspension-2026), [εr verisi](https://github.com/gsuberland/jlcpcb_autogenerated_stackups), [kenar yazısı](https://jlcpcb.com/blog/pcb-board-outline), [ayırma yazısı](https://jlcpcb.com/blog/pcb-depaneling-guide).
PCBWay: [sınırlar](https://www.pcbway.com/capabilities.html), [kart fiyatı](https://www.pcbway.com/orderonline.aspx), [dizgi fiyatı](https://www.pcbway.com/quotesmt.aspx).
Gümrük: [Genelge 2026/4](https://ticaret.gov.tr/data/695e56a213b8762ee8546909/2026-4%20Say%C4%B1l%C4%B1%20Genelge%202022_9%20Say%C4%B1l%C4%B1%20Genelgede%20De%C4%9Fi%C5%9Fiklik_Ustyazi.pdf), [Bakanlık soru-cevap](https://ticaret.gov.tr/gumruk-islemleri/sikca-sorulan-sorular/bireysel/posta-ve-hizli-kargo-muafiyeti), [Karar md. 126-128](https://orgtr.org/posta-idaresi-ya-da-hizli-kargo-tasimaciligi-yapan-sirketlerin-dolayli-temsilci-olarak-yetkili-kilinmasina-iliskin-sartlar-madde-126-128/), [İGV Kararı](https://ticaret.gov.tr/ithalat/ithalat-mevzuati/ithalat-rejimi-karari-igv-karari-ve-ithalat-tebligleri/2-ithalatta-ilave-gumruk-vergisi-uygulanmasina-iliskin-karar-karar-sayisi-3351-karar-metni-ve-tablolar-konsolide-edilmis-olup-gunceldir), damga vergisi RG 31.12.2025/33124 (5. mük.), müşavir tarifesi RG 30.12.2025/33123, [DHL terminal ücreti](https://gumruk.dhl.com.tr/Content/documents/SahislarIcinGumrukCekimIslemleri.pdf), [oran aracı](https://pcbwaytr.com/pcb-gumruk), [TCMB kuru](https://www.tcmb.gov.tr/kurlar/today.xml).
Türkiye: [Elektromall](https://www.elektromall.com.tr/pcb-stencil-online-siparis), [SpiFab](https://spifab.com/pcb-fiyat), [SpiFab gerçek maliyet](https://spifab.com/gercek-maliyet), [PCBWay Türkiye](https://pcbwaytr.com/fiyat-hesaplama?layers=4&qty=5&width=45&height=36), [ODASMT](https://odasmt.com/smd-dizgi/).

Ham veri: `veriler.json`. Hesap: `hesap/ornek_hesap.py`, `hesap/empedans.py`. Okunan belgeler: `okunan/`.
