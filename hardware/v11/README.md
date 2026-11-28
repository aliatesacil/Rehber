# REHBER v11 KiCad mekanik çalışma

Güncel mekanik hedef: **47 × 41 × 9,85 mm**, kordon ve toka dahil **en fazla 60 g**. `rehber-v11-fit.kicad_pro` dosyasını KiCad 9 ile açın. Üst bileşenler F.Fab, alt bileşenler B.Fab, kasa sınırı Eco1.User üzerindedir.

**Şema, pad, net veya bakır yol yoktur.** Kamera penceresinin 0,30 mm kalınlığı yalnız bir rezervdir; parça, montaj ve toleranslar doğrulanmadı. [Sonuç ve açık işler](../../docs/versions/V11.md).

Yeniden üretim: proje kökünde `python3 scripts/mechanical/build_v11_mechanical.py`, ardından `source scripts/env.sh` ve `python3 scripts/hardware/build_v11_fit.py`.

Gerçek şema ve netli PCB geliştirmesi [ortak elektrik projesinde](../v10/electrical/rehber-v10-electrical.kicad_pro) sürer. Bu projenin bütün parçalarının 9,85 mm kasaya yerleşimi henüz doğrulanmadı.
