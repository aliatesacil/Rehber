# v0.9 — KiCad mekanik yerleşim çalışması

`rehber-v09-fit.kicad_pro` veya `.kicad_pcb` KiCad'da açılır. **Elektrik devresi değildir; üretime gönderilmez.** Kart sınırı 43 × 37 mm, altı katman ve 0,6 mm kalınlık hedefidir. F.Fab katmanı üstteki paket/alan zarflarını, B.Fab pil ve aktüatör alanlarını, Eco1.User 47 × 41 mm gövdeyi gösterir. Net, pin, pad ve bakır yol bilinçli olarak eklenmedi; bağlantı uydurulmadı. DRC/ERC temizliği iddiası yoktur.

Bu dosya v0.5 PCB'nin küçültülmüş elektriksel karşılığı değildir. Tam şema, modem üretici land pattern'i, farklı EPAD gerektiren ESP32-S3FH4R2, RF matching, güç devreleri, kamera konnektörü ve gerçek pasifler doğrulanarak yeniden çizilmelidir. Modemin kamuya açık sayfasındaki ayrıntılı donanım/footprint belgeleri oturum açma gerektiriyor; burada pinleri tahmin edilmedi.

[Boyut, güç ve ağırlık fizibilitesi](../../docs/versions/V09.md) ve `component_candidates.csv` seçilen adayları ve henüz tedarik edilmemiş gereksinimleri ayırır. Eski firmware bu karta uygun değildir.
