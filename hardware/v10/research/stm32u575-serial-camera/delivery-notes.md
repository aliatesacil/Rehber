# Native UART hedefi teslim eki

İlk paket tam native build, host test ve ELF denetimini ayrı dizinde çalıştırdı; BIN eşliği geçti. Son rapor karşılaştırması `parent_target_files_changed` listesinin dosya sistemi dolaşım sırası farklı olduğu için durdu. Dosya sırası devre/firmware değişikliği değildir. İlk kaynak, betik, manifest ve inceleme ZIP'i korunur; ilk paketleme için başarılı son denetim iddiası yapılmaz.

`package_u575_serial_camera_delivery.py` teslim arşivinden aynı tam tekrarı yürütür. Test raporu aynen karşılaştırılır; native raporda yalnız değişen dosya adları listesi karşılaştırmadan önce sıralanır. Diğer bütün alanlar ve kaynak hash'leri aynı kalmalıdır. Native BIN hash'i birebir eşleşmelidir; ELF/MAP mutlak debug yolları nedeniyle hash eşliği kapsam dışındadır. Dağıtım için `release/rehber-stm32-seri-kamera-uart-hedefi-teslim.zip` ve `package-check.json` kullanılmalıdır.
