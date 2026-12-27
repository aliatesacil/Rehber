# REHBER — TÜBİTAK 2204-A (2027) belge paketi

**Ana alan:** Teknolojik Tasarım · **Tematik alan:** Erişilebilir Yaşam Teknolojileri
**Proje adı (11 kelime):** REHBER: Görme Engelli Bireyler İçin Kritik Bilgiyi Doğrulayarak Okuyan Giyilebilir Bileklik
**Son başvuru:** 4 Ocak 2027, saat 17:30 (TYBS). Hedef yükleme günü: 3 Ocak.

> **Durum (27 Aralık 2026):** Hesaplamalı deneyler, modeller ve yazılım hazır. Üründeki bütün model işleri yereldir (Gemma 4 E4B, Whisper, Piper, Tesseract); bulut modeli ve API anahtarı yoktur. **Ekip 26 Aralık'ta 1. prototipin toplandığını bildirdi; fotoğrafı ve fiziksel ölçümler (Deney A–C) henüz yok.** Rapordaki `⟦DOLDUR⟧` yer tutucuları bu ölçümlerle ve ekip onaylarıyla kapanacak ([KALAN_ISLER.md](KALAN_ISLER.md)). Şartnameye göre tamamlanmamış projeler elenir; bu yüzden ilk iş Deney A'dır ([YOL_HARITASI.md](YOL_HARITASI.md), 1.1).

## Önce bunu okuyun

1. [YOL_HARITASI.md](YOL_HARITASI.md): 3 Ocak yüklemesine kadar gün gün plan, sonra finale kadar aşamalar; karar noktaları, B planları, jürinin hoşuna gidecekler.
2. [KALAN_ISLER.md](KALAN_ISLER.md): Rapordaki her yer tutucu, kimin ne ölçerek dolduracağı ve ekibin onaylaması gereken cümleler.
3. [PROJE_RAPORU.md](PROJE_RAPORU.md): Şablon sırasında yazılmış rapor. Şu an 19 sayfa, yer tutucular hariç biçim denetimi temiz.

## Belgeler

| Dosya | Ne işe yarar | Ne zaman |
|---|---|---|
| [PROJE_RAPORU.md](PROJE_RAPORU.md) | Proje raporu (PDF'e çevrilip yüklenir) | Ön değerlendirme |
| [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) | TYBS alanları: büyük harfli ad, özet, anahtar kelimeler, yüklenecek dosyalar | Başvuru |
| [YOL_HARITASI.md](YOL_HARITASI.md) | Aşama aşama plan ve kontrol listeleri | Sürekli |
| [DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md) | Deney A–E ve ihtiyaç analizi: değişkenler, düzenek, adımlar, analiz | Aralık–Şubat |
| [DENEY_A_HIZLI_BASLANGIC.md](DENEY_A_HIZLI_BASLANGIC.md) | Deney A'nın araçları ve tam komutları | 26–31 Aralık |
| [DENEY_A_SONUC_SABLONLARI.md](DENEY_A_SONUC_SABLONLARI.md) | Sonuç gelince özete ve bulgulara konacak cümle kalıpları (olumlu, olumsuz, yapılmadı) | 31 Aralık – 1 Ocak |
| [KALAN_ISLER.md](KALAN_ISLER.md) | Yer tutucular ve ekip onayları tablosu | Sürekli |
| [OLCUM_YETISMEZSE.md](OLCUM_YETISMEZSE.md) | Yedek: ölçüm hiç yapılamazsa (tek komut) ya da yalnız Yol 1 ölçülürse raporda değişecek cümleler. Elenme riskini kaldırmaz | 29 Ara akşamı |
| [duzenek/](duzenek/) | Deney A'nın basılacak iki sayfası: masa şablonu ve punto kartları (%100 ölçek) | 26 Aralık |
| [veri/](veri/) | Deney veri şablonları (CSV) ve ekibin rapordaki 12 beyanı ([ekip_beyani.csv](veri/ekip_beyani.csv)) | Deneyler; beyan 1 Ocak'a kadar |
| [etik/](etik/) | İzin karar ağacı, gönüllü katılım ve veli onam formları, kurum dilekçesi, MEB izni hazırlığı, görüşme formu, veri yönetimi, risk değerlendirmesi | İnsanlı deneylerden önce |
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

# Ekibin 12 beyanından hangileri bekliyor (cevaplar: veri/ekip_beyani.csv)
python3 scripts/tubitak/ekip_beyani.py

# YEDEK: ölçüm hiç yetişmezse dürüst sürüm (asıl hedef Deney A; bu sürüm elenme riskini kaldırmaz)
.tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py

# EK BELGELER tek PDF (≤ 10 MB; malzeme listesi, küçültülmüş montaj rehberi, ham tablolar, konfor tablosu, formlar, karar günlüğü)
.tools/report-python/bin/python scripts/tubitak/ek_belgeler.py

# Biçim denetimi: başlık, özet, bölüm sırası, atıf ↔ kaynakça, yer tutucu; --son ile PDF, form ve ekler de. --pdf: yüklenecek dosya
python3 scripts/tubitak/rapor_denetle.py                    # taslak
python3 scripts/tubitak/rapor_denetle.py --son --ad "Ad Soyad" --ad "Okul Adı" --pdf release/tubitak-2204a/REHBER_rapor.pdf   # yüklemeden önce

# Deney A araçları sırasıyla: deney_a_netlik.py, deney_a_sunucu.py, deney_a_hazirla.py, deney_a_cek.py, deney_a_calistir.py
# (tam komutlar: DENEY_A_HIZLI_BASLANGIC.md)

# Deney D sunucusu: kadraj koçu kapalı (B0) ya da açık (B1); izin ve onam olmadan deney başlamaz
.tools/agent-e2e/bin/python scripts/tubitak/deney_d_sunucu.py --koc kapali

# Yapay zekâ beyanı kayıtlarla uyuşuyor mu (yükleme günü yeniden koşulur)
python3 scripts/tubitak/yz_kullanim.py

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
