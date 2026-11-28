# REHBER v10 KiCad mekanik yerleşimi

47 × 41 × 10,7 mm gövde hedefi için katalog parça adaylarıyla yerleşim. `rehber-v10-fit.kicad_pro` veya `rehber-v10-fit.kicad_pcb` KiCad 9 ile açılır. **Bu dosyada şema, pad, net veya bakır yol yoktur; üretime göndermeyin.**

Pil yan bölmeye alındı, kart L biçiminde ve 0,6 mm / 6 katman hedefindedir. Üst zarflar F.Fab, alt bileşen zarfları B.Fab, kasa sınırı Eco1.User üzerindedir. Footprint veya net doğrulaması yapılmış sayılmaz.

[Seçimler, kaynaklar ve açık işler](../../docs/versions/V10.md) · [Parça kayıtları](research/selected-candidates.json) · [Alternatifler](research/alternatives.json).

Yeniden üretim: `source scripts/env.sh && python3 scripts/hardware/build_v10_fit.py` (proje kökünden). Gerçek devre geliştirmesi bu alan çalışmasının yerine geçmelidir.

**Yeni elektrik çalışması:** [Güç alt devresi](power/README.md) ve [KiCad şeması](power/rehber-v10-power.kicad_pro) eklendi. Mekanik PCB ile henüz birleştirilmedi.

**Kontrol devresi:** [17 parçalı KiCad projesi](control/rehber-v10-control.kicad_pro), [GPIO planı ve test sonuçları](control/README.md). ERC 1 hata/6 uyarı: arayüzlerin kalan devreye bağlanması gerekiyor. Tam PCB hâlâ yok; kontrolcü footprint konumu da mekanik modele henüz eklenmedi.

**Birleşik elektrik projesi:** [Şema ve netli PCB](electrical/rehber-v10-electrical.kicad_pro). 134 parça / 148 footprint; [açık işler ve kontrol sonuçları](electrical/README.md). Bu PCB taslağı mekanik kutu dosyasından ayrıdır; yollar ve yerleşim tamamlanmadı.
