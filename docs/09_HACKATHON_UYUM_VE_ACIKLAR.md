# Hackathon uyumu ve teslim öncesi açıklar

Bu değerlendirme proje içindeki görev özeti, slayt/video transkriptleri, gereksinim tablosu, kaynak kodu ve kayıtlı yerel koşulara dayanır. Organizatörün sunucusuna veya web sayfasına bağlanılmamıştır. Bu nedenle gerçek API sözleşmesi ve gizli puanlama doğrulanmış kabul edilmemelidir.

## Görevin özeti

Global Connect Diaspora AI Sales Challenge, sentetik Türk girişimci personalarına kurgusal İstanbul etkinliğinin biletini satacak olay güdümlü bir ajan ister. Temel akış ses simülasyonu ile keşif, sunucudan fiyatlı teklif, WhatsApp/e-posta takibi, açık müşteri onayıyla tek sipariş ve CRM kaydıdır. 1.000 persona ölçeği; dil, bölge, para birimi, izin, doğru bilet/adet ve ısrar etmeyen satış önemlidir. Gerçek kişiyle temas veya ödeme diskalifiye riski taşır; üç kanaldan biri çalışmazsa puan tavanı düşer.

Puanların 25'i sandbox işlevselliğiyle ölçülür; kalan jüri puanları AI uygulaması, teknik derinlik/fizibilite, etki, inovasyon, ölçek ve demodur. Dolayısıyla kod doğruluğu tek başına sunum ve gerçek API kanıtı yerine geçmez.

## Uyum matrisi

| Alan | Mevcut kanıt | Değerlendirme |
|---|---|---|
| Sentetik veri / gerçek kişiye temas yok | Mock persona üretimi ve yalnız test sandbox'ı; istemci dış hostlara kapalı | Güçlü tasarım. Gerçek token ve canlı sözleşme testi henüz yapılmadı. |
| Ses + WhatsApp + e-posta, ortak bağlam | Orchestrator simülasyon ve mesaj uçlarını kullanıyor; konuşma geçmişi ortak | Kod akışı var; organizatör sandbox'ında üç kanalın çalıştığı kanıtlanmadı. |
| Sunucu fiyatı, teklif ve bilet | Ajan katalogdan paketi seçiyor; fiyatı yalnız `/quotes` yanıtından alıyor | İlk liste-fiyatı doğrulaması müşteri teklifi değildir. Sunucunun döndürdüğü uygun kampanya varsa yalnız o kodla tekrar quote alınır; ajan indirim/fiyat hesaplamaz. |
| Açık onay, tek sipariş, retry | Açık onay kapısı, SQLite sipariş tekilliği, idempotency anahtarları ve `429`/`Retry-After` geri çekilmesi | Gerçek `approval_id` event şeması belirsizdir; ajan onay id'si gelene kadar siparişi bekletir. |
| İzin/opt-out | Ajan durumu ve lead opt-out birleştirilerek gönderim öncesi kontrol ediliyor | Yerel kontroller, kanal değişimi ve opt-out senaryolarıyla test edilir; gerçek servis teslimat davranışı ayrıca doğrulanmalıdır. |
| 1.000 persona | Geçmiş RuleBrain simülasyonları 0 ihlal bildirmiş | Mekanik ölçek kanıtı; kendi kural simülatörü olduğundan dönüşüm oranı ve gizli senaryo başarısı kanıtı değildir. |
| Konuşma kalitesi | CRM segmenti başlangıç bağlamıdır; ilk soru rolü tekrar etmek yerine hedeflenen sonucu sorar | Model; sadece yayınlanmış CRM alanlarını ve geçmiş konuşmayı görür. Çıktı kural denetiminden geçer; gerçek model sağlayıcısının bakiye/anahtar hatasında koşu durur ve kalite sonucu sayılmaz. API kalitesi bu çalışma sırasında harici model çağrısıyla ölçülmedi. |
| 21 günlük kadans / saat dilimi | Yerel mock saatinde gün 1–21 ilerletilir; müşteri zaman sinyali verirse tek nazik takip planlanır | İlk temas keşif, takip yalnız müşterinin söylediği kanal/zaman penceresinde; ikinci otomatik takip yeni bir müşteri zaman sinyali ister. Gerçek sandbox'ın saat ucu ayrıca doğrulanmalıdır. |
| Demo ve jüri anlatısı | Web paneli konuşma gününü, kararını, teklifin taslak/final durumunu ve 21 günlük koşuyu gösterir | Panel gelir ile kârı ayırır: maliyet/marj verisi olmadan kâr iddiası yapmaz. |

## Öncelikli açıklar

1. **Sandbox sözleşmesi yalnız yerelde doğrulandı.** Adaptör `/api/v1`, mesaj thread alanları, opak cursor, quote, hold, uygunluk ve ses simülasyonu uçlarına göre güncellendi. Gerçek token ve gerçek sunucuda üç kanallı küçük smoke testi hâlâ zorunlu.
2. **Sipariş onayı için gerçek onay kimliği belirsiz.** Ajan event içindeki `approval_id` alanını bekleyip güvenle tekrar deneyebilir; ancak organizatörün bunun hangi event/alanla geldiğini doğrulamak hâlâ gerekir. Yerel mock geliştirme yardımcısını kullanır.
3. **Model kalitesi ayrı kanıt ister.** OpenAI ajan+persona koşusu denendi; sağlayıcı `HTTP 429 credit_balance_exhausted` döndürdü. Panel bu durumda koşuyu durdurur; şablon metinlerle kalite sonucu üretmez. ChatGPT/Codex kullanım kredisi API kuruluş bakiyesinden ayrı olabilir. API kuruluşunda kullanılabilir kredi olduğunda önce tek persona smoke, sonra seri ve insan gözden geçirmeli küçük örnek yapılmalıdır.
4. **Uyum tablosu dürüst sınırla okunmalı.** Yerel mock başarısı gerçek üç kanal veya gizli senaryo başarısı değildir; gerçek token ile kısa smoke test hâlâ zorunludur.
5. **Fiyat açıklaması korunmalı.** Bir kampanya kodu ancak quote yanıtındaki `eligible_campaigns` içinde ise uygulanabilir. Eğer gerçek sözleşme bu alanı vermiyorsa adapter kampanyasız quote ile kalmalıdır.
6. **Kâr verisi yok.** Sandbox maliyet, komisyon veya marj sağlamadıkça raporda yalnız doğrulanmış gelir yazılabilir; “en yüksek kâr” için bu veri organizatörden istenmelidir.
7. **Test altyapısı.** Testler artık yerel gerçek HTTP mock'u ile çalışır; sistemin loopback port açmasına izin verilen temiz ortamda `pytest -q` teslimden önce tekrar koşulmalıdır.

## Teslim öncesi önerilen sıra

1. Yeni/temiz bir sanal ortamda `pytest -q` ve 21 günlük rules persona koşusunu tekrar çalıştır.
2. Gerçek sandbox'tan `approval_id` kaynağını ve eligibility event gövdesini doğrula.
3. Ekip onayıyla gerçek sandbox'ta küçük, üç kanallı smoke testi yap; ardından `agent.main evaluate` ile resmî açık-senaryo raporunu al.
4. API modelini küçük bir örnekle insan değerlendirmesine tabi tut; anahtarı yalnız yerel ortam değişkeninde tut.
5. Sunumda mimariyi, guardrail'leri, teklifin sunucu kaynaklı olduğunu, 21 günlük takip kararını ve yerel/gerçek kanıt ayrımını göster.

## OpenAI yerel yapılandırması

Panel ve CLI `openai` ajan seçeneğini sunar. API anahtarını sohbete veya kaynak dosyasına koymayın. Güvenli yerel kurulum:

```bash
export OPENAI_API_KEY='yeni-anahtarınızı-buraya'
export OPENAI_MODEL='gpt-4.1-mini'
.venv/bin/python -m scripts.run_persona_tests --brain openai --customer rules --personas p01,p03
```

OpenAI kullanımı dış API çağrısı ve ücret doğurur; bu sürümde varsayılan değildir ve ancak açıkça seçilirse istek atar. Ana üretim ajanı yerel Ollama modeliyle (`AGENT_BRAIN=local`) çalışır; `auto` da yalnız yerel modeli seçer. `rules` yalnız deterministik test komutlarında kullanılabilir. Model ne olursa olsun fiyat, izin, opt-out, açık onay ve tek sipariş kararları kod seviyesinde zorunludur.
