# v23 — Spiral dinamik kablo bölümü adayı

[Hesap ve doğrulama](../../hardware/v10/research/dynamic-flex-spiral/README.md). [OpenSCAD kaynak](rehber_dynamic_flex.scad).

Bu yalnız kamera kablosunun **dinamik bölümünün** geometrik adayıdır. Kamera uçları, geçiş/fan-out, takviyeli kuyruk, soket, tutucular ve strain relief yoktur. Mevcut kamera/taşıyıcıyla çakışmalar ayrıca raporlanır; hiçbir parça fit elde etmek için silinmedi. Üretime hazır bir FPC değildir.

`angle=0/11.25/22.5/33.75/45`, `part="flex"` veya `part="assembly"`. Yalnız bu beş pozun mesh'i vardır; ara açılar için matematiksel model ayrı Python betiğindedir. Varsayılan0,10mm kalınlık gerçek katman/folyo seçimi değildir. Tam bileklik ve fiziksel sıkışma güvenliği doğrulanmış sayılmaz.

[Portlu taşıyıcı montaj adayı](assembly-ported.scad) ayrıca vardır; yalnız taşıyıcı geçişini ele alır, eski kamera kutusu çakışmaları çözülmüş değildir.
