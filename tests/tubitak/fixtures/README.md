# SENTETİK TEST VERİSİ — gerçek ölçüm değildir

Bu klasördeki CSV dosyaları **yalnız** [test_deney_analiz.py](../test_deney_analiz.py) için elle kurgulandı. Hiçbiri bir deneyden, bir kişiden ya da bir cihazdan gelmez. Rapora, postere ya da sunuma **giremez**.

- Her dosyanın ilk satırı `# SENTETİK TEST VERİSİ — gerçek ölçüm değildir ...` yorumudur. Analiz betiği bu satırı görünce çıktısının başına "Bu çıktı rapora girmez" uyarısını yazar.
- Sayılar, sonucu elle hesaplanabilsin diye seçildi (ör. Deney D'de her katılımcıda süre sırası aynı, Cochran Q = 12). Gerçekçi olmaları amaçlanmadı.
- `kim` sütunu `SENTETIK`, tarih `2000-01-01`. Katılımcı kodları (`G-01`, `E-01` …) uydurmadır; hiçbir kişiye karşılık gelmez.

Gerçek veri şablonları: [docs/tubitak-2204a/veri/](../../../docs/tubitak-2204a/veri/README.md).
