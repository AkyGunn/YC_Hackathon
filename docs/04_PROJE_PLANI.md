# Aşama 4 — Proje Planı ve Mimari

## 1. Hedef (puan haritasına göre)

| Hedef | Puana etkisi | Nasıl |
|---|---|---|
| 3 kanalın 3'ü de çalışsın | Tavan 50'yi engeller | Ses (`/simulations`), WhatsApp + E-posta (`/messages`) ayrı test edilir |
| Gizli senaryolarda doğru teklif, tek sipariş, izin, doğru kanal | **25 puan (sandbox)** | Deterministik kapılar + durum makinesi + idempotency |
| AI uygulaması / teknik derinlik | 20 + 15 | Claude ile yapılandırılmış karar, evaluator kapıları, persona-aware pazarlama |
| Ölçeklenebilirlik | 7 | 1.000 persona simülasyonu, eşzamanlılık, kalıcı durum |
| Diskalifiye riski = 0 | — | Kodda gerçek kanal SDK'sı yok; tek dış uç sandbox base URL |

## 2. Mimari

```
                 ┌───────────────────────── Sandbox (organizatör) ─────────────────────────┐
                 │ /events  /simulations  /quotes  /messages  /orders/confirm  /leads  /policies │
                 └───────────▲───────────────────────────────────────────────▲──────────────┘
                             │ poll (cursor)                                  │ HTTP + Idempotency-Key
┌────────────────────────────┴────────────────────────────────────────────────┴──────────────┐
│ agent/sandbox_client.py  — ADAPTER (şema geldiğinde tek değişecek dosya), retry, idem. key  │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ agent/orchestrator.py — OLAY DÖNGÜSÜ                                                         │
│   olay al → event_id dedup (SQLite) → ROUTER (olay tipine göre) → durum makinesi             │
│                                                                                              │
│   ┌────────── LLM karar noktaları (agent/brain.py) ──────────┐   ┌─ Deterministik kapılar ─┐ │
│   │ ClaudeBrain (Claude, JSON-schema çıktısı) | RuleBrain    │──▶│ agent/guardrails.py      │ │
│   │  • görüşmede sıradaki cümle / ihtiyaç çıkarımı           │   │  • fiyat = quote mu?     │ │
│   │  • bilet önerisi (katalogdan seçim, fiyat YOK)           │   │  • garanti dili yasak    │ │
│   │  • gelen mesaj niyeti: accept/decline/question/opt_out…  │   │  • opt-out kanal blok    │ │
│   │  • takip mesajı taslağı ({{PRICE}} yer tutuculu)         │   │  • onaysız sipariş blok  │ │
│   └──────────────────────────────────────────────────────────┘   │  • tek sipariş           │ │
│                                                                  └──────────────────────────┘ │
│ agent/persona.py — segment, dil, saat dilimi, mesaj açısı (pazarlama motoru)                  │
│ agent/store.py — SQLite: işlenen olaylar, lead durumu, siparişler (lead_id UNIQUE)            │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Lead durum makinesi
```
NEW ──ara──▶ CALLED ──teklif──▶ QUOTED ──takip──▶ FOLLOWING_UP ──"evet"──▶ CONFIRMED (terminal)
  │             │                  │                   │
  └─────────────┴──────────────────┴───────────────────┴──▶ LOST (red) / DO_NOT_CONTACT (tüm kanallar opt-out)
```
Geçişler **kodla** sınırlı; LLM sadece "bu mesajın niyeti ne / ne yazılmalı" der.

### Kanal seçimi kuralı (doğru kanaldan takip)
1. Opt-out kanallar elenir (istek hiç atılmaz).
2. Müşterinin **açıkça istediği** kanal (görüşmede/mesajda "WhatsApp'tan yaz") → öncelik.
3. Müşterinin **en son yanıt verdiği** kanal → cevap aynı kanaldan.
4. Persona'nın `preferred_channel`'ı.
5. Hiçbiri yoksa: e-posta (resmi teklif) .

### Fiyat akışı (altın kural #1)
`brain` bilet tipi seçer → `POST /quotes` → sunucu `quote_id, amount, currency` döner → mesaj şablonundaki `{{PRICE}}` **kodla** doldurulur → `guardrails.check_prices()` metindeki her sayısal tutarın quote/liste fiyatı olduğunu doğrular → gönderim.

### Sipariş akışı (altın kural #4 + tek sipariş)
`classify_reply == accept` **VE** kural tabanlı onay sinyali **VE** geçerli quote **VE** lead daha önce sipariş almamış → `POST /orders/confirm` (`Idempotency-Key = sha256(lead|order|quote_id)`) → CRM `status=won`.

## 3. Teknoloji seçimi

| Katman | Seçim | Neden |
|---|---|---|
| Dil | Python 3.12 | Hız, hackathon |
| LLM | **Claude Opus 5.5** (`claude-opus-5-5`), Messages API + JSON-schema structured outputs, `effort: low` | Yapılandırılmış ve güvenilir karar; ret durumu için sunucu taraflı `fallbacks` açık. Döngüyü biz yönettiğimiz için (olay güdümlü, deterministik kapılar) Managed Agents yerine Messages API |
| Yedek beyin | RuleBrain (anahtar kelime + şablon) | API anahtarı/kotası yoksa da sistem çalışır; testler deterministik |
| Durum | SQLite (WAL) | Kalıcı dedup, sıfır kurulum |
| HTTP | httpx | Retry + timeout |
| Test sandbox | FastAPI mock (1.000 persona simülatörü) | Gerçek sandbox şeması gelene kadar uçtan uca test |

## 4. Teslim planı (27 saat)

| Saat | İş |
|---|---|
| 0–2 | Belgeler, analiz, araştırma, plan (bu dokümanlar) |
| 2–6 | Mock sandbox + persona üretici + adapter |
| 6–10 | Orchestrator, durum makinesi, guardrails, RuleBrain |
| 10–13 | ClaudeBrain (structured outputs), persona/pazarlama motoru |
| 13–15 | 1.000 persona simülasyonu, skor kartı, testler |
| **Sandbox API açıklanınca** | `sandbox_client.py` alan eşlemesini güncelle, smoke test 3 kanal |
| Son 3 saat | Demo betiği, sunum, README |

## 5. Riskler ve önlemler

| Risk | Önlem |
|---|---|
| Gerçek sandbox şeması bizim varsayımdan farklı | Tüm HTTP tek adapter'da; alan eşleme tek yerde |
| LLM fiyat uydurur | Yer tutucu + çıkış doğrulama + blok |
| LLM "evet"i yanlış anlar | Çift onay: LLM sınıflandırma ∧ kural tabanlı sinyal |
| Ağ hatası → duplike sipariş | Deterministik Idempotency-Key + DB unique |
| Opt-out kanala deneme | Gönderim öncesi kapı; 403 alınırsa kanal kalıcı olarak opt-out işaretlenir |
| Kota/maliyet (1.000 persona × LLM) | `effort: low`, kısa çıktı, prompt caching (sabit sistem promptu), RuleBrain fallback |
| Gerçek kişiye ulaşma (diskalifiye) | Kodda gerçek kanal SDK'sı yok; base URL whitelist kontrolü |

## 6. 21 günlük satış planı (organizatörün sözlü isteği)

Organizatör: *"1.000 personaya 21 günlük bir satış planı kurmanızı bekliyoruz. İlk gün merhaba diyebilirsiniz, ilk gün satmayı deneyebilirsiniz. Ama 'almak ister misin' sorusunu bir kere, en etkili anda sorarsınız."*

| Gün | Aksiyon | Kanal | Kural |
|---|---|---|---|
| **1** | Herkese keşif görüşmesi (1.000 lead paralel). Rol, kişi sayısı, katılım günleri, tercih edilen kanal öğrenilir. İhtiyaç netse teklif + **tek** kapanış sorusu | Sesli (izin varsa) | Ses opt-out → doğrudan yazılı keşif |
| 1 | Görüşme kapanmadıysa: teklif özeti (quote ile) | Beyan edilen kanal | Fiyat = quote |
| 2–5 | Müşteri cevabına göre: itiraz → içerikli cevap; yanlış bilet → yeni quote; "evet" → sipariş + onay mesajı | Müşterinin yazdığı kanal | Çift anahtarlı evet |
| 6–10 | "Düşüneyim" diyenlere **tek** nazik hatırlatma, satış sorusu yok | Beyan edilen kanal | Tekrar baskı yok |
| 11–18 | Sessiz kalanlara değer içerikli tek dokunuş (program/konuşmacı/networking) — kadans tavanı 4 mesaj | Tercih edilen kanal | Opt-out = kalıcı sessizlik |
| 19–21 | "Son günler" bilgilendirmesi yalnızca **sunucu** bir son tarih/fiyat değişimi bildiriyorsa (uydurma kıtlık yok) | Beyan edilen kanal | Fiyat yine quote'tan |
| Her gün | CRM: durum, gerekçeli not, quote_id, segment | `/leads` | Doğrulanabilir |

Kodda karşılığı: olay döngüsü (`run`), `max_touches=4`, `reminders_sent ≤ 1`, terminal durumların geri açılmaması. Sandbox simüle gün bilgisini olaylarda verirse (`day`/`ts`), hatırlatmalar bu saate göre planlanır.
