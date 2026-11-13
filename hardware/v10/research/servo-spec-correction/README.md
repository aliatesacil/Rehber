# Servo veri düzeltmesi ve gövde içi yerleşim

Batarya da ana gövde içinde tutuldu. [Mekanik model ve sonuçlar](../../../../mechanical/v16-servo-spec/README.md):6,5mm ihtiyatlı servo zarfı, yerel ince üstkapak adayı, kapalı47×41×9,85mm,67büyükparça kontrolü,57,2g ölçülmemiş bütçe. [333Hz ARM sürücü](../stm32u575-servo333/README.md):2374taklit etkili senaryo,117.404baytflash.

[Üretici gözlemi](manufacturer-evidence.json) yükseklik çelişkisini açık tutar; garantili montaj ölçüsü/çıkış koordinatı/akım/backdrive bilgisi yoktur. [Tork hesabı](torque-audit.json) önceki6g üst yük ve0,25N proje kavrama değerlerini değiştirmeden, salt sabit menteşe sürtünmesiyle her bilek yönünde tutmanın bu varsayımlarla tutarsız olduğunu gösterir. Bu sonuç bütün mekanizmaların imkânsız olduğu veya belirlenen kuvvetin insan için güvenli olduğu anlamına gelmez.

[Bağımsız kontrol](independent-check.json), önceki12parça zarfını ve temel yığın/kütle/çakışma/tork hesaplarını denetler.310parçalı native devre değişmedi. Gerçek bağlantı/kavrama/körük/FPC/tolerans/tutma/RF/kuvvet/ömrü doğrulanmadan üretim veya sıkışma güvenliği onayı yoktur.
