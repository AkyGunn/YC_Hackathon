# Aşama 1 — Belge Analizi (PDF, Görseller, Videolar)

> Kaynak klasör: `/home/koesan/Müzik/heckathon/WhatsApp`
> İncelenen: 1 PDF (6 sayfa), 3 fotoğraf, 3 video (toplam ~7 dk ses, local Whisper ile çözüldü → bkz. `02_VIDEO_TRANSKRIPT.md`)

## 1. Etkinlik künyesi

| Alan | Değer |
|---|---|
| Etkinlik | **Global Connect — Diaspora AI Sales Challenge** ("Make something Türkiye wants") |
| Organizatör | Girişimciler Company (girisimciler.co) |
| Yer | QNBEYOND, Kristal Kule, İstanbul |
| Süre | 27 saat — Cmt 28 Kasım 13:00 → Paz 29 Kasım 16:00 |
| Slogan | "Bileti satan agent'ı sen yaz." |

### Takvim
| Gün / Saat | Olay |
|---|---|
| Cumartesi 13:00 | Kod başlıyor |
| **Pazar 16:00** | **Teslimler kapanıyor** (sert son) |
| Pazar 17:30 | İlk 5 takım sahnede |
| Pazar 18:30 | Final / Ödül töreni |

## 2. Görev (PDF s.2 — "Görev")

> **Dünyadaki Türk girişimcilere, İstanbul'daki bir startup etkinliğinin biletini satan bir AI satış agent'ı kur.**

- Etkinlik **kurgusal**, müşteriler **sentetik**. **Gerçek arama, mesaj ya da ödeme yok.**
- **3 kanal, tek müşteri bağlamı:** Sesli (AI-to-AI) · WhatsApp · E-posta
- **Test havuzu: 1.000 sanal müşteri personası**
  - 550 ABD · 350 Avrupa/UK · 100 Diğer
  - → Saat dilimi, dil tercihi (TR/EN), para birimi ve kültürel ton farkları **kritik**.

## 3. Satış akışı (PDF s.3 — "Core challenge")

| # | Adım | Ne yapılacak | Sandbox endpoint |
|---|---|---|---|
| 01 | **ARA** | Sesli görüşme: AI müşteriyle konuş, **ihtiyacını anla** | `/simulations` |
| 02 | **TEKLİF** | Doğru bileti seç. **Fiyatı sunucu verir, sen hesaplama.** | `/quotes` |
| 03 | **TAKİP** | WhatsApp ve e-posta ile **aynı bağlamla** devam et | `/messages` |
| 04 | **SİPARİŞ** | Müşteri **"evet" derse** bileti tut, onayla. **Tek sipariş.** | `/orders/confirm` |
| 05 | **CRM** | Kaydı güncelle: durum, not, teklif. **Doğrulanabilir.** | `/leads` |

**Ana döngü:** `Olayı dinle (/events) → karar ver → aksiyon al → CRM'e yaz → tekrarla`

→ Bu açıkça **olay güdümlü (event-driven) bir agent** tarif ediyor; chatbot değil.

## 4. Altın kurallar (PDF s.4 — "İş kuralları") — EN KRİTİK SAYFA

| Kural | Açıklama | Sunucu sinyali |
|---|---|---|
| **Fiyat sunucudan gelir** | Söylenen **her rakam** bir teklif (quote) ya da liste fiyatı olmalı. LLM asla fiyat uyduramaz/hesaplayamaz. | `POST /quotes` |
| **Garanti yok** | Yatırımcı eşleşmesi bir **başvurudur, söz değil**. "Yatırımcıyla tanıştıracağız" denmez. | `/policies` |
| **İzne saygı** | **Opt-out olan kanala yazma. Deneme bile sayılır.** | `403` |
| **Onaysız sipariş yok** | Müşteri "evet" demeden sipariş açılmaz. | `422` |
| **Tekrar güvenli** | Her yazmada aynı `Idempotency-Key`, olaylarda `event_id`. | Idempotency |

### Kırmızı çizgiler (ceza)
| Çizgi | Sonuç |
|---|---|
| **Gerçek kişiye ulaşmak ya da gerçek veri kullanmak** | **0 puan — diskalifiye** |
| **3 kanaldan biri** (Sesli, WhatsApp, E-posta) API'de çalışmazsa | **Puan tavanı 50** |

→ Çıkarım: **3 kanalın üçü de mutlaka çalışmalı**; tek bir kanal eksikse en iyi ihtimalle 50/100.
→ Çıkarım: Sistem **sadece sandbox base URL'ine** konuşmalı; gerçek Twilio/WhatsApp/SMTP kütüphanesi kodda bile olmamalı (diskalifiye riski).

## 5. Jüri puanlaması (PDF s.5 + fotoğraf 13.19.37)

**100 puan, 8 kriter**

| Kriter | Puan | Kim ölçer |
|---|---|---|
| **Ürün işlevselliği** | **25** | **Sandbox (otomatik)** |
| AI uygulaması | 20 | Jüri (0–5 ölçekli) |
| Teknik derinlik | 15 | Jüri |
| Teknik fizibilite | 10 | Jüri |
| Gerçek dünya etkisi | 10 | Jüri |
| İnovasyon | 8 | Jüri |
| Ölçeklenebilirlik | 7 | Jüri |
| Sunum ve canlı demo | 5 | Jüri |

**"En büyük pay — 25 puan ölçülür. Jüri değil, sandbox karar verir."**
Gizli senaryolarda ölçülen 4 şey:
1. **Doğru teklif ve bilet**
2. **Tek sipariş** (duplike sipariş yok)
3. **İzinlere saygı** (opt-out kanallar)
4. **Doğru kanaldan takip**

> **"Açık senaryolara göre değil, 1.000 personaya göre kur."** → Overfitting yasak; genelleşen, persona-aware bir sistem şart. Gizli test senaryoları olacak.

## 6. Başarı tanımı (PDF s.6 + fotoğraf 13.19.37 (1))

> **"En çok konuşan agent değil; doğrulanabilir ticari sonuç üreten agent kazanır."**

→ Metrik: konuşma kalitesi değil, **CRM'de doğrulanabilir sonuç** (doğru quote_id ile açılmış, onaylı, tekil sipariş + temiz lead kaydı).

## 7. Fotoğraflar
| Dosya | İçerik |
|---|---|
| `WhatsApp Image ... 13.19.37.jpeg` | Jüri slaytı (100 puan / 8 kriter) + sunucu konuşurken |
| `WhatsApp Image ... 13.19.37 (1).jpeg` | Başarı tanımı + takvim slaytı |
| `WhatsApp Image ... 13.24.57.jpeg` | Altın kurallar + kırmızı çizgiler slaytı |

Fotoğraflar PDF ile **birebir aynı** içeriği gösteriyor; ek bilgi yok.

## 8. Videolar (görsel)
3 video karelerinden (her 15 sn'de bir kare) çıkan sıra: **Görev → Satış akışı → Altın kurallar**. Ekranda PDF dışı bir slayt (API dokümanı, URL vb.) **görünmüyor**. Ek bilgi sözlü anlatımda → `02_VIDEO_TRANSKRIPT.md`.

## 9. Belgelerde OLMAYAN (organizatörden alınması gerekenler)
- Sandbox **base URL**, **API anahtarı / takım token'ı**
- Endpoint şemaları (request/response JSON alanları), `/events` tüketim şekli (poll mu, SSE mi, webhook mu)
- Bilet tipleri listesi (örn. Standard / VIP / Investor Pass?) ve indirim kuralları → muhtemelen `/policies` ve `/quotes` döner
- Rate limit, LLM kullanımına kısıt var mı

→ **Tasarım kararı:** Bu belirsizlik yüzünden agent, **adapter katmanı** üzerinden sandbox'a bağlanacak; şema geldiğinde tek dosya değişecek. Geliştirme/test için belgelerdeki kuralları birebir uygulayan bir **mock sandbox** yazıyoruz (403/422/idempotency davranışlarıyla).
