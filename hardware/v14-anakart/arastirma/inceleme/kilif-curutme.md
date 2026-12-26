# Kılıf bulgusu K1: çürütme denemesi

25 Aralık 2026. Projede hiçbir dosya değiştirilmedi. Kart ve parça yok: ölçüm yok, yalnız çizim ve hesap. Betikler ve kopya kartlar: `inceleme/kilif_curutme_is/`.

## Karar: K1 doğru

Çürütemedim. Belgeleri ve hesabı baştan yaptım; öbür ajanın notuna (`kilif.md`) en son baktım.

| İddia | Kendi baktığım | Sonuç |
|---|---|---|
| U7'de ipek baskı işareti yok | 02:37 tarihli kılıf: F.SilkS'de yalnız "REF**" yazısı; nokta F.Fab'da (-1,7; -1,5) | doğru |
| U3'te hiçbir katmanda işaret yok | F.Fab ve F.CrtYd'de yalnız dikdörtgen | doğru |
| Aday kartta ikisi de 0 | `rehber-v14-aday.kicad_pcb` (02:43): U3 = 0, U7 = 0 çizim; parça adları da gizli; karta eklenmiş yazı yok | doğru |
| Öbür yönlü parçalarda işaret var | U1, U2, U4, U5, U6, U8, U9, Q1, Q2 üçgen; D1 çubuk; J4, MK1 nokta | doğru |
| U7 pedleri 90° dönünce aynı | KiCad şekilleriyle: 90, 180, 270°'de bakır farkı 0,000 mm², pasta farkı 0,000. Maxim 90-0031 Rev C çiziminde de köşe işareti yok | doğru |
| Yanlış yönde VSYS toprağa kısa | 7. pede (VSYS) 90°: 3, 180°: 15, 270°: 11 numaralı uç gelir; üçü de GND (MAX98357 s.15). Öbür iki GND ucu her üç durumda da toprak pedlerine oturur | doğru |
| U3 ters takılırsa 3,3 V gelmez | 180°: VIN ucu RST_N pedine, VOUT ucu VSYS pedine, EN ucu 3V3 pedine gelir (TPS63802 s.4) | doğru |
| JLCPCB işaret yoksa soruyor, üretim bekliyor | PCB Assembly FAQ (Part 2), madde 2 ve 10, 9 Eylül 2026; bugün yeniden okundu. "Common PCBA After-Sales Issues" (9 Eylül 2026) da 1. ucun yanına nokta öneriyor | doğru |

## Bulguya eklenecekler

- **GND uçlarının içeride bağlı olması** veri sayfasında açık yazmıyor. Güçlü dayanak: s.15'te 3, 11 ve 15 aynı satırda ve aynı yonganın öbür kılıfında (WLP) tek GND topu var (C2).
- **U3'te tehlike daha az.** Sol pedler 0,6 mm, sağ pedler 0,9 ve 1,3 mm. 180° dönünce pedler üst üste gelmez (fark 0,85 mm², toplam bakır 1,95 mm²); dikkatli bakan yönü pedden anlar. U7'de anlayamaz.
- **U7 ters takılırsa** U2 çıkışı keser: OUT, BAT'ın 250 mV altına 250 µs'den uzun inerse kapanır, 60 ms'de bir yeniden dener (BQ24075 s.12 ve s.24). Kart çalışmaz; yonga sökülüp çevrilir.
- En olası sonuç hatalı dizgi değil, e-posta ve gecikmedir; çünkü üretici işaret yoksa soruyor.

## Durum (10:30)

- Projedeki kılıflar 09:55'te yeniden üretilmiş; iki nokta da artık dosyada.
- 10:10-10:11'de yazılan yeni deneme kartlarında (`is/e5`, yolları henüz çekilmemiş) iki nokta da var.
- `rehber-v14-aday.kicad_pcb` hâlâ 02:43 tarihli ve noktasız.

## Önerilen yer doğru mu

Evet. Yeni kılıfları KiCad 9.0.2 ile ölçtüm:

| | U7 (-1,70; -1,40) | U3 (-1,30; -1,55) |
|---|---|---|
| Çap | 0,45 mm | 0,45 mm |
| Kendi maske açıklığına | 0,250 mm | 0,173 mm (köşe yuvarlak; köşe düz sayılırsa 0,153) |
| Gövdenin altında kalan | %2 (gövde en büyükken %11) | %0 |
| Avlunun dışına taşan | 0,025 mm | 0,075 mm |

JLCPCB sınırı: ped ile ipek baskı arası 0,15 mm, en ince çizgi 0,15 mm (PCB Capabilities, "Legend"). İkisi de uyuyor. Tohum 8'in (`is/e4`) kopyasına noktaları ekleyip KiCad denetimini koştum: yeni uyarı çıkmadı (97 önce, 97 sonra).

## Önerinin atladığı yan etki: geçiş deliği noktayı deliyor

`v14_board.py` yol çekerken ipek baskıya bakmıyor; geçişi noktanın altına koyabiliyor. KiCad denetimi de bunu söylemiyor, çünkü geçişler maskeyle örtülü.

24 yollu deneme kartında (`is/e3`, `is/e4` ve aday) noktanın düşeceği yere baktım:

| Nokta | Altında delik olan kart | En kötü | Aday kart | Tohum 8 (hatasız çekilen) |
|---|---|---|---|---|
| U7 | 19 / 24 | noktanın %44'ü delik | %0,6 | %15 |
| U3 | 8 / 24 | %44 | %0 | %19 |

En kötü hâlde noktadan 0,075 mm'lik bir halka kalır; üreticinin en ince çizgisi 0,15 mm. JLCPCB "PCB Silkscreen: All You Need to Know" (güncelleme 10 Kasım 2026): ipek baskıyı pedlerin, geçişlerin ve açık yolların üstüne koymayın.

Üretim dosyasında yalnız ipek baskı katmanına bakan bunu göremez: nokta orada tam görünür. Delik katmanı üstüne konmalı.

Aynı sorun öbür işaretlerde de var. Pedi 180° dönünce aynı kalanlar: Q2 16/24 (en kötü %39), U9 11/24 (%17), U8 7/24 (%26), U2 5/24 (%37), MK1 5/24 (%44).

## Daha iyi düzeltme (denendi)

Noktalar kalsın. Yol çekici, işaretlerin altını geçişe kapatsın. `Grid.__init__` sonuna:

```python
for fp in b.GetFootprints():                            # 1. uç işaretinin altına geçiş deliği gelmesin
    for d in fp.GraphicalItems():
        if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == p.F_SilkS and d.GetShape() in (p.SHAPE_T_CIRCLE, p.SHAPE_T_POLY):
            s = p.SHAPE_POLY_SET()
            d.TransformShapeToPolygon(s, p.F_SilkS, 0, p.FromMM(0.003), p.ERROR_OUTSIDE)
            line = s.Outline(0)
            win, away = self.window([(p.ToMM(line.CPoint(i).x), p.ToMM(line.CPoint(i).y)) for i in range(line.PointCount())])
            self.maps[-1][win][away < VIA_HOLE / 2 + SAFE] = -1
```

Kendi klasörümde, `is/e4` yerleşimleriyle, 120 turla denedim:

| Yerleşim | Kapatılan işaret | Çekilemeyen | KiCad: çekilmemiş / hata | İşaretin altında delik |
|---|---|---|---|---|
| tohum 8 | U3, U7 | 0 / 264 | 0 / 0 | %0 |
| tohum 3 | U3, U7 | 0 / 264 | 0 / 1 (avlu çakışması, önceden de vardı) | %0 |
| tohum 8 | 13 işaretin hepsi | 0 / 264 | 0 / 0 | hepsinde %0 |

Aynı iki yerleşimin eski hâli de 0 eksikle çekilmişti; kural yolu bozmadı. Yalnız iki yerleşim denendi; tohum 1'i yarıda durdurdum.

## Bilemediklerim

- Örtülü geçişin üstündeki boyanın gerçekte nasıl duracağı. JLCPCB'nin soru sayfasında (answers/158) yanıt yok.
- Üreticinin hatalı takma olasılığı. Sayı bulamadım.
