# OCR ve ses servisi

Sınırlı boyutta JPEG alır, Türkçe metin okur ve 16 kHz mono MP3 döndürür. Üretimde Caddy arkasında HTTPS ile çalışır.

## Bileşenler

| Dosya | Görev |
|---|---|
| `app.py` | WSGI uygulaması; `/v1/read` uç noktası, boyut/kimlik doğrulama, OCR ve MP3 üretimi |
| `Dockerfile` | Servis imajı |
| `compose.yaml` | OCR + Caddy birlikte çalıştırma |
| `Caddyfile` | HTTPS, istek boyutu ve zaman aşımı sınırları |
| `requirements.txt` | Python bağımlılıkları |
| `.env.example` | Ortam değişkeni örneği |

## Ortam değişkenleri

- `REHBER_TOKEN`: Cihazın `Authorization: Bearer ...` anahtarı. Rastgele ve en az 32 bayt olmalı.
- `REHBER_DOMAIN`: Caddy'nin sertifika alacağı alan adı.

## Çalıştırma

```sh
cd services/ocr
cp .env.example .env
# .env içine REHBER_TOKEN ve REHBER_DOMAIN yaz
docker compose up --build
```

## Test

```sh
python3 -m unittest tests/service/service_test.py
```

Test, HTTP sözleşmesini ve gerçek JPEG doğrulamasını denetler; OCR motoru ve ağ katmanı taklit edilir. Fiziksel cihaz, gerçek TLS ve üretim yükü doğrulanmadı.

## Güvenlik sınırları

- JPEG en fazla 2 MiB, çözünürlük en fazla 8 MP.
- Caddy istek gövdesini 2 MiB ve zaman aşımını 60 saniye ile sınırlar.
- Servis konteyneri salt okunur dosya sistemi, 512 MB bellek, 2 CPU ve 64 PID sınırıyla çalışır.
- Yanıt `Cache-Control: no-store` taşır.
