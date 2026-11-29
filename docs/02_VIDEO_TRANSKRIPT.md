# Aşama 2 — Video Transkripti (Local Whisper) ve Sözlü İpuçları

## Yöntem
- Ses `ffmpeg` ile çıkarıldı (16 kHz mono) → gürültü azaltma (`highpass 120 Hz, lowpass 7 kHz, afftdn, loudnorm`).
- **Local** `faster-whisper`: önce `medium` (VAD açık), sonra daha iyi sonuç için `large-v3` (CPU, int8, Türkçe, alan terimleriyle `initial_prompt`).
- Not: Sistemdeki hazır `whisper` komutu bozuktu (Python 3.13/3.14 paket uyumsuzluğu); geçici bir venv'de faster-whisper kuruldu. Video çekimleri kalabalık salonda telefondan yapıldığı için transkriptte bozuk cümleler var; aşağıda **yalnızca güvenle çıkarılabilen** bilgiler yorumlandı.

| Video | Süre | Ekranda | Konuşmacı |
|---|---|---|---|
| `13.14.57.mp4` | 3:51 | Görev → Satış akışı slaytları | Organizatör (takım elbiseli) |
| `13.17.35.mp4` | 1:32 | Satış akışı → Altın kurallar | Organizatör |
| `13.18.40.mp4` | 1:35 | Altın kurallar | İkinci konuşmacı (teknik ekip) |

## Ham transkript — seçme bölümler (large-v3)

**Video 2 (13.17.35):**
> "Sisteminizde olacak tam bir satış… **B2B satış yapıyorsunuz** gibi düşünün…"
> "**21 gün süreniz var** ve 24 saat…" · "Yarın pazar günü saat 2'ye kadar vaktiniz olacak."
> "**24 saatiniz iş aralıkları bölünmüş gibi** düşünür… son günü sorun. **Son gün gelen birisi**… göz önünde bulundurmak lazım."
> "Kimin için belki **erken yapmak daha önemli**. Kiminin **toplantısı olacak**. Kimine… **hangi gün gelebilirsin diye sormak** gerekecek."
> "En büyük gol… **en çok satış yapan, en çok gelir elde eden** … model."
> "**Fiyatı belirleyecek size, paketleri belirleyecek, zaten hepsini görebileceksiniz.**"

**Video 3 (13.18.40):**
> "…**müşterinin onayına gelmeden onaylı sipariş** işaretleri… bu büyük bir olumsuzluk."
> "…'**ben istemiyorum**' dediğinde eğer **zorlarsa** müşteriyi…" (zorlamak cezalı)
> "…size görebileceğiniz bilgi olacak."

**Video 1 (13.14.57) — large-v3:**
> "…personalar… kimi **milyonlarca dolar yatırım almış**, kimi **orta seviyede**… **[bütçe] sıkıntısı olan, zaman sıkıntısı olan**, farklı durumları olan, **ailesi olan**, **bir hafta gelebilecek olan, üç hafta gelebilecek olan, bir gün gelebilecek olan**… bir sürü persona… biletlerinizi satmasını istiyoruz."
> "**Hedefimiz … en çok kârı kazanmak.**"
> "**Bilet fiyatları var, belirli biletler var, biletlerin [kapsamları] farklı.** Bir haftalık bir etkinlik var. Bir haftalık … için olan biletler var, … yanında **standart** … biletler var."
> "[Satıcı] pazarlık yapıyor: gelmek ister misiniz, standart ister misiniz? **Üç kişi**… Biz diyoruz ki **4 kişi**… tamam 4 kişi olur diyor… **Belki biz 3 kişi de gitmeyecektik ama 4 kişi dediği için öyle satın aldık.**" (→ upsell / grup satışı örneği)
> "Bu **1000 personaya 21 gün**… **21 günlük bir satış planı kurmanızı bekliyoruz.** İlk gün merhaba diyebilirsiniz, ilk gün satmayı deneyebilirsiniz."
> "Ama satışta şu var: **'almak ister misin' sorusunu bir kere sorarsın ve en etkili olduğun anda sorarsın.** B2B/B2C yapmış herkes bilir. **Sürekli 'alır mısın, alır mısın' diye bir şey olmaz.**"
> "[Agent'ların] en çok karşılaşılan sıkıntısı … amacı satış olunca **her şüpheli soruda 'satın almak ister misin?'** diye sürekli satmaya çalışması … [müşteri] hazır değilken zorlanınca satın almayacak."
> "**3 kanalımız** olacak… sesli görüşmede **TTS gibi bir model eklemiyoruz**." (ses AI-to-AI, metin üzerinden simüle)

## Çıkarılan gereksinimler (PDF'te yazmayan, sözlü eklenenler)

| # | Sözlü ipucu | Sistemdeki karşılığı |
|---|---|---|
| 1 | **Personalar çok çeşitli**: çok yatırım almış / orta seviye / bütçe sıkıntılı / zamanı kısıtlı / aileli | Rol çıkarımı + itiraz modülü (fiyat/zaman/değer) + persona-aware değer önerisi |
| 2 | **Etkinlik birden fazla gün/hafta**, biletlerin kapsamı farklı; "hangi gün gelebilirsin" sorulmalı | Claude prompt'u: "biletler gün/süreye göre değişiyorsa önce hangi günler katılabileceğini sor"; katalog `/policies`'ten dinamik |
| 3 | **Grup pazarlığı / upsell**: "3 kişi… 4 kişi olur"; hedef **en çok kâr** | Görüşmede tek soruyla "tek mi, ekipten biri de gelir mi?" keşfi; kişi sayısı çıkarımı (`infer_party_size`); `POST /quotes` **`quantity`** ile; grubun tamamına uyan paket (Team Pack vb.). Claude prompt'u: dürüst gelir maksimizasyonu, uydurma indirim/kıtlık yok |
| 4 | **Israrcı olma**: kapanış sorusunu **bir kez**, en emin olunca sor; hazır değilse zorlama | Kapanış sorusu bir kez; itirazda içerikli cevap, tekrar baskı yok; "düşüneyim" → tek nazik hatırlatma |
| 5 | **"İstemiyorum" diyeni zorlama** | `decline` → `LOST`, kibar kapanış, bir daha satış yok |
| 6 | **Onaysız sipariş büyük ceza** | Çift anahtarlı onay kapısı (LLM ∧ kural ∧ quote) |
| 7 | **21 günlük satış planı** isteniyor (simüle zaman); zamanlama önemli (erken ulaşılması gerekenler, son gün gelenler, toplantısı olanlar) | Olay döngüsü sürekli çalışır (`agent.main run`); 1.000 lead paralel → ilk gün herkese temas; tek nazik hatırlatma; 21 günlük kadans planı → `04_PROJE_PLANI.md §6` |
| 8 | **Fiyatı ve paketleri sunucu belirleyecek** | Katalog güdümlü agent: rol→bilet eşlemesi ve Claude'un bilet listesi `/policies`'ten |
| 9 | **B2B satış zihniyeti**, hedef: **en çok satış ve gelir** | Ölçülen metrik: doğrulanabilir sipariş + doğru bilet; doğru paket (grup) → gelir |
| 10 | Ses için **TTS/STT yok**, AI-to-AI metin | `/simulations` turları metin; ses altyapısı (Pipecat/LiveKit) gereksiz |
