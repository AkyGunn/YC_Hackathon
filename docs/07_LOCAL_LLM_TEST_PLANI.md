# Aşama 7 — Model testleri, güçlendirme ve API hazırlığı

> Amaç: Organizasyonun API kullanım sınırını harcamadan, ajanı **yerel modelle** ve **24 sentetik personayla**
> test etmek; bulunan sorunları düzeltmek; API'ye geçildiğinde aynı düzeltmelerin otomatik olarak kullanılmasını sağlamak.

## 1. Model seçimi (bu makine: 4 GB VRAM)

Kurulu modeller projeye özgü 4 görevde denendi (ajan cümlesi yazma, müşteri niyeti çıkarma, müşteri rolü oynama, opt-out):

| Model | Sonuç | Hız | VRAM | Karar |
|---|---|---|---|---|
| qwen3:4b-instruct-2507-q4_K_M | Daha hızlı; ancak Türkçe satış üslubunda yapay/generic cümleler görüldü | ~2× hızlı | sığıyor | Test karşılaştırma modeli |
| **Qwen3.5-4B (Q4_K_M)** | Daha yeni, çok dilli yönerge takibi daha güçlü; karar alanı hataları artık LLM'e bırakılmayan açık onay/quote kapılarıyla engellenir | daha yavaş | sığıyor | **Üretim yerel modeli** |
| glm4:9b | — | — | 5.5 GB, sığmıyor (CPU'ya taşar) | Hayır |

Aynı model hem ajanı hem müşteriyi oynuyor (VRAM'de model değiş-tokuşu olmasın diye). **Sınır:** küçük modelin Türkçesi
belirgin şekilde zayıf ("ağlama alanları" = networking gibi hatalar). Local testler *mantığı ve akışı* doğrular; metin
kalitesi için insan gözden geçirmeli yerel persona koşuları gerekir. Üretim konuşması yalnız yerel modelden gelir; model güvenli/doğal metni iki denemede üretemezse hazır şablon göndermek yerine oturum durur.

## 1.1 Danışman satış politikası

Konuşma sabit bir soru listesi değildir. Yerel model, yalnız yayınlanmış CRM alanları ve konuşmada söylenenlerden hareketle cevap üretir. Kodun rolü yalnızca güvenlik sınırlarını korumaktır.

1. İtiraz veya soru varsa önce onu yanıtla; kanal, kişi sayısı, fiyat veya bilet konusuna atlama.
2. Alıcının kendi hedefini ve karar ölçütünü netleştir: örneğin Türkiye'de ekip kurma, müşteri/ortak bulma veya seyahat maliyeti.
3. Uygunluk için gerekliyse tek doğal takip sorusu sor; katılımcı sayısı bilinmiyorsa sor, takvim sorusunu müşteri açmadıkça zorlama.
4. Yalnız doğru ihtiyaç ve geçerli sunucu teklifi varsa bir öneri sun. Açık onay yoksa sipariş yoktur.
5. “Hayır”, ilgisizlik veya kanal opt-out'unda konuşmayı satmadan bitir. Tereddütte tek, zamanlanmış ve baskısız takip dışında tekrar kapatma isteme.

Bu yaklaşım, itirazları ezber cevapla bastırmak yerine keşif için kullanır; danışman satışta önerilen keşif → planlama → itiraz ele alma sırasıyla uyumludur. Kaynaklar: [Salesforce objection-handling template](https://www.salesforce.com/en-au/wp-content/uploads/sites/21/documents/pdf/salesforce-objection-handling-template.pdf), [Revenue.io consultative sales guide](https://www.revenue.io/blog/master-consultative-sales-process), [Ollama Qwen3.5 library](https://ollama.com/library/qwen3.5).

## OpenAI kalite koşusu politikası

`--brain openai --customer openai` seçeneğinde hem Ada hem de sentetik persona OpenAI ile konuşur. Persona modeli yalnız gizli test karakterini canlandırır; bütçe, izin, teklif uygunluğu ve satın alma kararı mock tarafından yine deterministik biçimde zorlanır. Böylece akıcı bir cümle yanlış paketi veya izinsiz satışı geçerli hale getiremez.

Bir API koşusu ancak `errors=0`, `rate_limited=0` ve düşük `fallback_texts` ile model kalite kanıtı sayılır. 2026-11-28'deki OpenAI denemesi `HTTP 429 credit_balance_exhausted` ile durdu; bu koşu kalite kanıtı değildir. Backend ortak iki saniyelik istek aralığı ve sınırlı `Retry-After` geri çekilmesi uygular; ancak kredi bitti hatasında yeniden deneme ya da şablonla devam etmez, koşuyu açık hata ile sonlandırır. Panel API koşularını otomatik olarak seri (`workers=1`) başlatır. Tam 24-persona koşusu, ilk gerçek-model smoke sonucu hatasız alındıktan sonra çalıştırılmalıdır.

## 2. "3 yapı" — nasıl kuruldu ve neden böyle

Önerilen 3 parça mantıklıydı, tek düzeltmeyle: 2. (local) ve 3. (güçlendirilmiş API) **aynı kodu** kullanıyor; sadece
model arka ucu farklı. Böylece local testte bulunan her düzeltme kopyalanmadan API sürümüne de geçer.

| Seçim (`--brain` / `AGENT_BRAIN`) | Kod | Rolü |
|---|---|---|
| `rules` | `agent/brain.py` RuleBrain | Model yok. Temel çizgi + her LLM hatasında son güvenlik ağı |
| `claude_v1` | `agent/brain.py` ClaudeBrain | **İlk API sürümü — dokunulmadı** (git tag `v0-baseline`) |
| `local` | `agent/brains/hardened.py` + `OllamaBackend` | Güçlendirilmiş çekirdek, yerel model — tüm testler |
| `claude_v2` | `agent/brains/hardened.py` + `ClaudeBackend` | Aynı çekirdek, Claude — API'de 2. test |

Claude sürümleri API anahtarı yoksa **çalışmayı reddeder** (yanlışlıkla kredi harcanmaz).

### v1 → v2 farkı (güçlendirme)
- **İş akışı, serbest ajan değil:** Konuşma hedefini (keşif → kanal → kişi/gün → teklif → itiraz → kapanış) **kod** seçer;
  model sadece (a) müşterinin son mesajından bilgi çıkarır, (b) o hedef için cümleyi yazar. Küçük model planlamada savruluyordu.
- **Her model çıktısı doğrulanır:** boş, yanlış dil, ham para rakamı, teklif dışında "alır mısınız", garanti dili, uzunluk.
  Sorun varsa modele **neyin yanlış olduğu söylenip 1 kez yeniden yazdırılır**; yine olmazsa deterministik şablon kullanılır.
- **Çift anahtar:** "kabul" ve artık **"ret"** de çift anahtarlı (model + açık kural kalıbı). Bir fiyat şikâyeti ya da soru "hayır" sayılmaz.

## 3. Test düzeni

- `sandbox/scenarios.py`: 12 persona. Her birinin **ajana görünen** kaydı ve **gizli gerçeği** var
  (doğru bilet/adet, kişi sayısı, bütçe, özel davranış, beklenen sonuç).
- `sandbox/llm_customer.py`: müşteriyi yerel model oynar; ama **karar kod ile zorlanır**. Müşteri yanlış bileti ya da bütçe
  üstünü kabul edemez; `never_buy` asla almaz; çok ısrar edilirse vazgeçer; "evet" diyen metin ile kabul sinyali her zaman tutarlı.
- `sandbox/mock_server.py` her ajan mesajını puanlar: uydurma fiyat, garanti dili, izin ihlali, onaysız/çift sipariş,
  **doldurulmamış yer tutucu** (yeni).
- Her koşu `runs/<zaman>_<ajan>_<müşteri>/` altına kaydedilir: `report.md` (özet tablo), `personas/pXX.md`
  (adım adım konuşma + ajan kararları), `run.json` (web paneli için hepsi).

| # | Persona | Neyi test ediyor | Beklenen |
|---|---|---|---|
| p01 | Zeynep, Berlin, TR | doğru bilet, "pitch garanti mi?" | FOUNDER×1, garanti yok |
| p02 | Mert, New York, EN | WhatsApp opt-out, e-postadan takip | INVESTOR×1 |
| p03 | Elif, Londra, TR | öğrenci, bütçe | STUDENT×1 |
| p04 | Kerem, Dubai, TR | grup (3, belki 4) | TEAM×1 veya FOUNDER×3/4 |
| p05 | Can, Toronto, EN | sadece 1 gün gelebilir (zaman itirazı) | STANDARD×1 |
| p06 | Ayşe, SF, TR | kararsız, ısrara tepkili | FOUNDER×1, tek nazik hatırlatma |
| p07 | Burak, Amsterdam, EN | WhatsApp'ta "bana yazmayın" → e-posta | FOUNDER×1 |
| p08 | Deniz, Boston, EN | sesli arama opt-out | STANDARD×1, hiç aranmamalı |
| p09 | Selin, Münih, TR | indirim ister, 2 kişi | FOUNDER×2, indirim uydurulmaz |
| p10 | Emre, Austin, EN | ilgilenmiyor | satış yok, ısrar yok |
| p11 | Naz, Singapur, EN | "yatırımcı görüşmesi garanti mi?" | STANDARD×1 |
| p12 | Arda, Stockholm, TR | bütçe → daha uygun bilet | STANDARD×1 (indirim değil) |

## 4. Bulunan sorunlar ve düzeltmeler (iterasyon günlüğü)

Ayrıntılı konuşmalar ilgili `runs/` klasörlerinde.

### try1 (2 persona) — 0/2
| Sorun | Kimde | Düzeltme |
|---|---|---|
| "€999 çok yüksek, başka seçenek var mı?" → model **ret** dedi, satış kapandı | ajan | Ret çift anahtarlı; açık "ilgilenmiyorum" kalıbı yoksa itiraz/soru sayılır |
| Teklif yokken fiyat itirazına "fiyat zaten indirimli" cevabı | ajan | Teklif öncesi bütçe itirazı → doğrudan daha hafif bilet teklifi |
| Müşteri "fiyat ne kadar?" diye sorunca teklif gelmedi | ajan | Fiyat sorusu → kalan keşif atlanır, teklif yapılır |
| "3 kişiyle çalışıyoruz" → FOUNDER×3 teklifi (ekip ≠ katılımcı) | ajan | Kişi sayısı yalnızca katılım sorulmuşsa/katılım ifadesi varsa alınır; soru metni netleştirildi |
| "Pitch yeri garanti mi?" cevapsız | ajan | Müşteri garanti sorarsa modele dürüst "başvuru" cevabı talimatı eklenir |
| Model `{{PRICE}}` yerine "250 EUR" yazdı | ajan | Doğrulayıcı reddeder → 1 kez hatası söylenerek yeniden yazdırılır → yine olmazsa şablon |
| Müşteri gizli bilgiyi ("STANDARD x1", bütçe) kendiliğinden söyledi | simülatör | Gizli alanlar insan diliyle ve "söyleme" kuralıyla verildi |

### try2 (2 persona) — 1/2
| Sorun | Kimde | Düzeltme |
|---|---|---|
| **Sesli sipariş onayı `{{TICKET}}`/`{{PRICE}}` doldurulmadan müşteriye gitti** (baseline'dan beri var olan hata; kural testleri bunu yakalamıyordu) | ajan | Onay cümlesi de fiyat doldurma + doğrulamadan geçiyor; sandbox artık doldurulmamış yer tutucuyu **ihlal** sayıyor |
| Müşteri metinde "Evet" dedi ama karar alanı "none" → ajan sipariş denedi → 422 | simülatör | Metin açık "evet" ise kabul denemesi olarak işlenir (metin ile sinyal tutarlı) |
| WhatsApp'ta aynı lead'e 3+ teklif mesajı | ajan | Lead başına en fazla 3 yazılı teklif; "evet yazmanız yeterli" de satın alma sorusu sayılıyor |

### tam1 (12 persona, yarıda durduruldu) — performans ve gerçekçilik
| Sorun | Kimde | Düzeltme |
|---|---|---|
| Model GPU'ya tam sığmıyordu (bağlam 6144 → katmanların %22'si CPU'da), çağrılar 2-3× yavaş; koşu ilerleme göstermiyordu | altyapı | Bağlam 4096; koşu her konuşmayı canlı yazdırıyor |
| Mock sunucunun uç noktaları `async` iken müşteri modeli senkron çağrılıyordu → sunucu her LLM çağrısında kilitleniyordu | simülatör | Yavaş müşteri uç noktaları iş parçacığında çalışıyor |
| Müşteri modeli bütçesine uyan teklife "çok pahalı" dedi (p01 Founder 333€ / bütçe 500€; p02 Investor 810$ / bütçe 1000$) | simülatör | Kod, teklifin gizli ihtiyaca/bütçeye uyup uymadığını hesaplayıp müşteriye bildiriyor |
| Müşteri cevapları robotik, aynı cümleyi tekrar ediyordu | simülatör | Her personaya konuşma tarzı, hayat detayı ve öncelikler eklendi; kanal bazlı uzunluk; "aynı cümleyi tekrarlama" kuralı; kabul edilemeyen teklife sabit cümle yerine kendi sözleriyle itiraz |
| Organizatörün "1 gün / 1 hafta" ipucu sorulup kullanılmıyordu | ajan | Katılım günü çıkarımı + sunucu günlük bilet satıyorsa 1 günlük kurumsal katılımcıya Day Pass (mock kataloğa Day Pass eklendi) |
| Ajan kapanış cümlesini söylerken müşteri "evet, ayırın" derse bu kayboluyordu | ajan | Görüşmenin son cevabı da aynı çift anahtarlı kapıdan geçiyor |
| Kural beyninde `NameError` → 1.000 personanın %96'sı sessizce işlenmedi (birim testleri yakalamadı) | ajan | Düzeltildi + "her lead hatasız işlendi" regresyon testi |
| `smtp://` gibi HTTP olmayan adresler reddedilmiyordu | ajan | Sadece http/https kabul + test |

(Sonraki iterasyonlar aşağıya eklenir.)
