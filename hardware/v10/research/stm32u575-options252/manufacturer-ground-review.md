# nRF9151 toprak ve ısı rezervinin sınırları

47 × 41 × 9,85 mm, kordon/toka dahil ≤60 g hedefi için yapılan bu inceleme yerleşim kurallarını değiştirmez. Modeldeki U901 karşı yüz rezervi, modül avlusunun tamamını kapsayan **proje varsayımıdır**. Üreticinin karşı yüzün tümüyle boş tutulmasını zorunlu kıldığı iddia edilmez. İncelenen belgelerden bu zorunluluk çıkarılamaz; rezervi kaldırmak için de mevcut tasarımda doğrulanmış bir bakır/via/ısı alternatifi yoktur.

Nordic, toprak bağlantısını elektrik, ısı ve mekanik bağlantı olarak tanımlar. Modül çevresinde sürekli toprak düzlemleri ve üst katmandan iç toprak katmanlarına çok sayıda via önerir; metal dolgulu via ısı iletimine yardımcı olur. Pin 15 ve 40 üzerinden tek başına sinyal referansı veya VDD bypass dönüşü kurulmamalıdır. [Üretici: GND](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/gnd.html?contentId=5OYcyf5HhhaGFkJz74LcOg).

Sinyal katmanlarına komşu dönüş düzlemi, sürekli RF toprağı ve 50 ohm yollar gözetilmelidir. RF through-via saplamaları ve komşu düzlem açıklıkları ayrıca değerlendirilmelidir. [Üretici: PCB stack-up](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/pcb_stack_up.html?contentId=hAMpO_HZkUUtvaGq7NCRUw).

Üreticinin termal tablosu 74 × 54 × 1,2 mm, yüksek bakır kaplamalı altı katmanlı test kartına aittir. 25,5 °C/W modül–ortam değeri bu küçük, 0,6 mm hedef PCB’ye doğrudan uygulanamaz. PA'nın ana ısı yolu pin108’dir; kötü ısı tasarımı LTE/GNSS çalışmasını durduran korumayı tetikleyebilir. [Üretici: Thermal design](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/thermal_design.html).

**Karar:** tam karşı yüz rezervi bu aşamada korunur. Yeni üretilebilir katman/via geometrisi, elektriksel bağlantı, RF/ısı hesabı ve son ürün ölçümü olmadan rezerv küçültülmedi. Önceki ayrı native toprak örneğindeki vias/alanlar, yeni modelin rastgele konumuna uygulanmış veya termal olarak yeterli kabul edilmez. Çip avlusunun iki yüzde ayrılması tek başına ısı, anten veya üretilebilirlik kanıtı değildir.

İnceleme: 2026-10-11. Fiziksel örnek yok; tüm ürünün sığdığı, 60 g olduğu veya pil ömrü doğrulanmış değildir.
