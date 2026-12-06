# REHBER — TÜBİTAK 2204-A (2027) belge paketi

**Ana alan:** Teknolojik Tasarım · **Tematik alan:** Erişilebilir Yaşam Teknolojileri
**Proje adı (11 kelime):** REHBER: Görme Engelli Bireyler İçin Kritik Bilgiyi Doğrulayarak Okuyan Giyilebilir Bileklik
**Son başvuru:** 4 Ocak 2027, saat 17:30 (TYBS). Hedef yükleme günü: 3 Ocak.

> **Durum (6 Aralık 2026):** Hesaplamalı deneyler, modeller ve yazılım hazır. **Fiziksel prototip ve fiziksel ölçümler (Deney A–C) henüz yok.** Rapordaki `⟦DOLDUR⟧` yer tutucuları bu ölçümlerle doldurulacak. Şartnameye göre tamamlanmamış projeler elenir; bu yüzden ilk iş [YOL_HARITASI.md](YOL_HARITASI.md) dosyasındaki 1. haftadır.

## Önce bunu okuyun

1. [YOL_HARITASI.md](YOL_HARITASI.md): Bugünden finale kadar haftalık plan, karar noktaları, B planları, jürinin hoşuna gidecekler.
2. [PROJE_RAPORU.md](PROJE_RAPORU.md): Şablon sırasında yazılmış rapor. Şu an 18 sayfa, yer tutucular hariç biçim denetimi temiz.

## Belgeler

| Dosya | Ne işe yarar | Ne zaman |
|---|---|---|
| [PROJE_RAPORU.md](PROJE_RAPORU.md) | Proje raporu (PDF'e çevrilip yüklenir) | Ön değerlendirme |
| [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) | TYBS alanları: büyük harfli ad, özet, anahtar kelimeler, yüklenecek dosyalar | Başvuru |
| [YOL_HARITASI.md](YOL_HARITASI.md) | Aşama aşama plan ve kontrol listeleri | Sürekli |
| [DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md) | Deney A–E ve ihtiyaç analizi: değişkenler, düzenek, adımlar, analiz | Aralık–Şubat |
| [veri/](veri/) | Deney veri şablonları (CSV) | Deneyler |
| [etik/](etik/) | İzin karar ağacı, gönüllü katılım ve veli onam formları, kurum dilekçesi, MEB izni hazırlığı, görüşme formu, veri yönetimi, risk değerlendirmesi | Bu hafta |
| [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) | 50+ zor jüri sorusu, güçlü cevaplar, kavram sözlüğü, prova planı | Bölge, final |
| [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) | Poster yerleşimi, 10 dakikalık sunum, stant demosu, tanıtım videosu, broşür | Video: başvuru; geri kalanı: bölge |
| [UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) | Elenme sebepleri ve biçim kuralları, kaynaklı kontrol listesi | Yüklemeden önce |
| [ENGLISH_SUMMARY.md](ENGLISH_SUMMARY.md) | İngilizce bir sayfalık özet ve 2 dakikalık anlatım (uluslararası seçim) | Final |
| [PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md](PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md) | Aylık çizelge ve karar günlüğü | Rapor, stant |
| [sekiller/](sekiller/) | Rapor ve poster şekilleri, otomatik üretilmiş sayı özeti ([SAYILAR.md](sekiller/SAYILAR.md)) | Rapor, poster |
| [kaynaklar/](kaynaklar/) | Resmî 2204-A rehberi ve rapor rehberi PDF'leri | — |

Eski taslaklar (28 Kasım 2026) `docs/archive/tubitak-2204a-2026-11-28/` altında duruyor.

## Komutlar

```sh
# Şekiller ve sayı özeti (ölçüm JSON'larından; elle sayı yazılmaz)
.tools/report-python/bin/python scripts/tubitak/rapor_sekilleri.py

# Rapor → DOCX + PDF (Times New Roman 12, 2,5 cm, tek aralık) ve sayfa sayısı
.tools/report-python/bin/python scripts/tubitak/rapor_docx.py

# EK BELGELER tek PDF (≤ 10 MB; malzeme listesi, küçültülmüş montaj rehberi, ham tablolar, konfor tablosu, formlar, karar günlüğü)
.tools/report-python/bin/python scripts/tubitak/ek_belgeler.py

# Biçim denetimi: başlık, özet, bölüm sırası, atıf ↔ kaynakça, yer tutucu, sayfa sınırı
python3 scripts/tubitak/rapor_denetle.py                    # taslak
python3 scripts/tubitak/rapor_denetle.py --son --pdf release/tubitak-2204a/REHBER_rapor.pdf   # yüklemeden önce

# Deney A: fotoğraf klasörünü üç okuma yolundan geçirip CSV'ye yazar (önce --kuru; belirteç REHBER_TOKEN ortamda)
.tools/placement-python/bin/python scripts/tubitak/deney_a_calistir.py --fotolar release/deney-a/fotolar.csv --altin release/deney-a/altin.csv --sunucu https://<sunucu> --ca <yerel-ca.crt> --kuru

# Deney analizleri (Wilson, McNemar, Friedman, Cochran Q, SUS, karışıklık matrisi)
python3 scripts/tubitak/deney_analiz.py --help

# Hesaplamalı deneyleri yeniden üretmek (yeni değişiklik ölçülürken yeni tohum kullanın)
.tools/placement-python/bin/python scripts/tests/benchmark_dual_reader.py --images 1500 --seed 21 --out release/reports/dual-reader-benchmark-seed21.json
.tools/placement-python/bin/python scripts/tests/benchmark_framing.py --trials 300 --seed 22 --out release/reports/framing-benchmark-seed22.json
```

`.tools/report-python` yerel bir sanal ortamdır (`python-docx`, `matplotlib`). Yoksa şöyle kurulur: `python3 -m venv .tools/report-python && .tools/report-python/bin/pip install python-docx matplotlib`.

## Değerlendirme ağırlıkları (resmî formlar)

| Aşama | Problem | Yöntem | Yaratıcılık ve Etki | Sonuçlar ve Tartışma | Sunum ve Hakimiyet |
|---|:-:|:-:|:-:|:-:|:-:|
| Ön değerlendirme | 20 | 20 | 30 | 30 | — |
| Bölge / Final | 15 | 10 | 15 | 20 | **40** |

Ön değerlendirme puanının %30'u bölgeye taşınır. Etik ihlali puanlanmaz, doğrudan elenme sebebidir.
