# REHBER — TYBS Başvuru Alanları (kopyala-yapıştır)

Bu sayfadaki metinler TÜBİTAK Yönetim Bilgi Sistemi (TYBS) başvuru ekranına girilir. **Özet, rapordaki Özet ile birebir aynı olmalıdır.** Rapor değişirse bu sayfayı da güncelleyin.

Son başvuru **4 Ocak 2027, saat 17:30**'dur. Biz 3 Ocak'ta yükleyeceğiz. Başvuru, kapanıştan sonraki 3 iş günü içinde geri çekilebilir.

---

## 1. Proje kimliği

| Alan | Girilecek değer |
|---|---|
| **Proje Ana Alanı** | Teknolojik Tasarım |
| **Proje Tematik Alanı** | Erişilebilir Yaşam Teknolojileri |
| **Proje Adı** (TYBS'ye BÜYÜK HARFLE; başvurudan sonra **değiştirilemez**) | REHBER: GÖRME ENGELLİ BİREYLER İÇİN KRİTİK BİLGİYİ DOĞRULAYARAK OKUYAN GİYİLEBİLİR BİLEKLİK |
| Kelime sayısı | 11 (sınır 15) |

**Alan gerekçesi.** Projenin nihai amacı görme engelli bireylerin günlük yaşamını kolaylaştıran giyilebilir bir cihazdır. Yazılım bileşenleri bu amaca hizmet ettiği için ana alan *Yazılım* değil *Teknolojik Tasarım*'dır. Rehber, tematik alan *Erişilebilir Yaşam Teknolojileri* için görme engelliler için teknolojileri açıkça örnek verir. Alan seçimi başvuru kapanınca değiştirilemez.

## 2. Özet (TYBS özet alanı; formül yazılamaz; 150–250 kelime)

> Görme engelli bireyler ilaç kutusundaki doz ve son kullanma tarihi gibi kritik bilgileri okumak için çoğunlukla başkasına ya da telefona ihtiyaç duyar. Telefon bir eli meşgul eder; yapay zekâ asistanları ise sayıları yanlış okuyup emin bir sesle söyleyebilir. Bu projenin amacı, bileğe takılan düşük maliyetli bir kamerayla kritik bilgiyi elleri serbest bırakarak ve yanlış bilgi söylemeden okuyan REHBER bilekliğini tasarlamak ve sınamaktır. Mühendislik tasarım sürecini izledik: gereksinimleri belirledik, dört alternatifi karar matrisiyle karşılaştırdık, hazır modüllerle bir prototip ve bilek eğriliğine göre bedenlenen giyilebilir bir gövde tasarladık. Üç yenilik geliştirdik: iki ayrı okuma aynı değeri vermedikçe kritik sayıyı söylemeyen çift okuyucu, yazının kesildiği yönü söyleyen kadraj koçu ve tek motorla ayırt edilebilen titreşim sözlüğü. Gerçek bir yazı tanıma motoruyla ve daha önce kullanılmamış sentetik etiket görüntüleriyle yaptığımız ölçümde 67.500 benzetilmiş yanlış okumanın yalnız 10'u kullanıcıya ulaştı; doğru değerlerin %98,4'ü söylenmeye devam etti. İki okuyucunun aynı hatayı yaptığı en kötü durumda bile bu risk, yazı tanıma motorunun kendi hata oranıyla (%0,24–1,07) sınırlı kalmaktadır. Kadraj koçu kesik yazıda %96,2 doğru yön verdi ve tam kadrajlı 600 görüntünün hiçbirinde gereksiz uyarı vermedi. Konfor modelinde bedenlendirme, basıncı eşiğin altında tutulan bilek sayısını 20/45'ten 45/45'e çıkardı. ⟦DOLDUR: Deney A'nın tek cümlelik sonucu.⟧ Sonuç olarak hesaplamalı ölçümler, kritik bilgiyi telefonsuz ve doğrulayarak okuyan bir bilekliğin uygulanabilir olduğunu göstermektedir.

Şu anki uzunluk: 205 kelime (yer tutucu hariç). Deney cümlesi en fazla 40 kelime olabilir. Uzunluğu `python3 scripts/tubitak/rapor_denetle.py` ile denetleyin.

Deney cümlesi için olumlu ve olumsuz kalıplar: [DENEY_A_SONUC_SABLONLARI.md](DENEY_A_SONUC_SABLONLARI.md). Sayılar yalnız ölçülünce yazılır.

### 2a. Özetin ölçümsüz hâli (yalnız yedek rapor yüklenirse)

Asıl hedef Deney A'dır; ölçüm yapıldıysa bu metin **kullanılmaz**. Yalnız `REHBER_rapor_olcumsuz.pdf` yüklenirse girilir ve o raporun özetiyle birebir aynıdır (betik karşılaştırır, farklıysa durur). Uzunluk: 213 kelime. Bu sürüm elenme riskini kaldırmaz ([OLCUM_YETISMEZSE.md](OLCUM_YETISMEZSE.md)).

> Görme engelli bireyler ilaç kutusundaki doz ve son kullanma tarihi gibi kritik bilgileri okumak için çoğunlukla başkasına ya da telefona ihtiyaç duyar. Telefon bir eli meşgul eder; yapay zekâ asistanları ise sayıları yanlış okuyup emin bir sesle söyleyebilir. Bu projenin amacı, bileğe takılan düşük maliyetli bir kamerayla kritik bilgiyi elleri serbest bırakarak ve yanlış bilgi söylemeden okuyan REHBER bilekliğini tasarlamak ve sınamaktır. Mühendislik tasarım sürecini izledik: gereksinimleri belirledik, dört alternatifi karar matrisiyle karşılaştırdık, hazır modüllerle bir prototip ve bilek eğriliğine göre bedenlenen giyilebilir bir gövde tasarladık. Üç yenilik geliştirdik: iki ayrı okuma aynı değeri vermedikçe kritik sayıyı söylemeyen çift okuyucu, yazının kesildiği yönü söyleyen kadraj koçu ve tek motorla ayırt edilebilen titreşim sözlüğü. Gerçek bir yazı tanıma motoruyla ve daha önce kullanılmamış sentetik etiket görüntüleriyle yaptığımız ölçümde 67.500 benzetilmiş yanlış okumanın yalnız 10'u kullanıcıya ulaştı; doğru değerlerin %98,4'ü söylenmeye devam etti. İki okuyucunun aynı hatayı yaptığı en kötü durumda bile bu risk, yazı tanıma motorunun kendi hata oranıyla (%0,24–1,07) sınırlı kalmaktadır. Kadraj koçu kesik yazıda %96,2 doğru yön verdi ve tam kadrajlı 600 görüntünün hiçbirinde gereksiz uyarı vermedi. Konfor modelinde bedenlendirme, basıncı eşiğin altında tutulan bilek sayısını 20/45'ten 45/45'e çıkardı. Sonuç olarak hesaplamalı ölçümler, kritik sayıyı iki okumayla doğrulayan bir bilekliğin uygulanabilir olduğuna işaret etmektedir; gerçek fotoğrafla ve toplanmış cihazla henüz ölçüm yapılmamıştır.

## 3. Anahtar kelimeler (en çok 5)

görme engelli; giyilebilir teknoloji; optik karakter tanıma; dokunsal geri bildirim; yapay zekâ güvenliği

Rapordaki satırla aynıdır. TYBS kılavuzu (s. 8) "5 kelimeden çok anahtar kelime girilememektedir" der. Sistem her sözcüğü ayrı sayıp bu listeyi kabul etmezse yedek: **erişilebilirlik; giyilebilir; bileklik; okuma; doğrulama**. Yedek kullanılırsa rapordaki satır da aynı yapılır ve PDF yeniden üretilir.

## 4. Yapay zekâ kullanım beyanı

Raporun başındaki beyanla aynı olmalıdır. TYBS'de ayrıca "Destek Süreçlerinde Üretken Yapay Zekânın Sorumlu ve Güvenilir Kullanımı Rehberi'ni Okudum, Onayladım" kutusu işaretlenir. Önce rehberi gerçekten okuyun: https://tubitak.gov.tr/sites/default/files/2026-01/UYZ_Rehberi_v04_TR.pdf

Beyanı yazarken şunlara dikkat edin:
- Kodlama yardımı ve analiz kodu üretimi, beyan edilmesi gereken "önemli ölçüde kullanım" sayılır.
- Beyan iki şeyi ayırır: geliştirme ve yazımda kullanılan araç (Claude Code) ve ürünün içinde çalışan yerel modeller (Gemma 4 E4B, Whisper, Piper, Tesseract; telefon uygulamasında Google ML Kit).
- "Ekip onayı" yazan yer tutucular ekibin kendi beyanıdır; başkası dolduramaz.
- Kişisel veri ve yayımlanmamış katılımcı verisi yapay zekâ araçlarına **girilmez**.
- Beyan doğru ve eksiksiz olmalıdır. Standda "Bu kodu kim yazdı, nasıl çalışıyor?" sorusuna her öğrenci cevap verebilmelidir.

## 5. Yüklenecek dosyalar

| Dosya | Kural | Durum |
|---|---|---|
| Proje raporu (PDF) | Şablona uygun; 2–20 sayfa, ekler dahil; Times New Roman 12; 2,5 cm kenar boşluğu; tek satır aralığı; iki yana yaslı | `scripts/tubitak/rapor_docx.py` ile üretilir |
| EK BELGELER (tek PDF) | En çok 10 MB; dosya adı en çok 25 karakter ve kişisel bilgi içermez (ör. `REHBER_ekler.pdf`) | Malzeme listesi, montaj özeti, ham veriler, konfor tablosu, form şablonları |
| İzin belgeleri (PDF) | MEB araştırma izni ve kurum izni (varsa) | Bkz. [etik/README.md](etik/README.md) |
| Tanıtım videosu (isteğe bağlı) | mp4, en çok 3 dakika, en çok 10 MB | Senaryo: [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) |

## 6. Rapor bölümleri (şablon sırası)

Proje Ana Alanı / Tematik Alanı / Adı → Yapay Zeka Araçları Kullanım Beyanı → Özet + Anahtar Kelimeler → Amaç → Giriş → Yöntem → Proje İş-Zaman Çizelgesi → Bulgular → Sonuç ve Tartışma → Öneriler → Kaynaklar → Ekler.

Abstract şablonda yoktur ve rapor Türkçe yazılır. İngilizce özet finalde, uluslararası seçim için ayrıca hazırlanır.
