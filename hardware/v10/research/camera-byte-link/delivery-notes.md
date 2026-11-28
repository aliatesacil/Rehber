# Teslim paketi eki

İlk `scripts/release/package_camera_byte_link.py` kaynak arşivini ve hash manifestini oluşturduktan sonra, ayrı dizin tekrarında eski `camera-capture-session` yolunu kullandığı için durdu. İlk betik, manifest ve inceleme ZIP'i değiştirilmedi; ilk ZIP için başarılı tekrar iddiası yapılmaz.

Düzeltilmiş teslim betiği `scripts/release/package_camera_byte_link_delivery.py` önce ilk manifestteki bütün dosyaları ve atalarının hash'lerini doğrular. Teslim arşivine bu notu, ek betiği ve delivery-manifesti ekler. İzole tekrarın hedefi doğru `camera-byte-link` dizinidir. Kaynak/test/ARM nesnesi değişmez. Teslim paketi `release/rehber-kamera-sinirli-bayt-baglantisi-teslim.zip` olup son package-check ve release replay raporu başarılı teslimi tanımlar. `README.md` içindeki ilk ZIP adı ilk inceleme kaydını tanımlar; tekrarı doğrulanmış dağıtım için teslim ZIP'i kullanılmalıdır.
