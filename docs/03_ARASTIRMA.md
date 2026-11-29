# Aşama 3 — İnternet Araştırması (Benzer Sistemler, Agentik Mimari, Satış & Pazarlama)

Amaç: Case'in istediği sistemi en profesyonel şekilde kurmak için (1) benzer açık kaynak projeleri, (2) agentik mimari literatürünü, (3) satış/pazarlama pratiklerini ve (4) güvenilirlik/uyum desenlerini taramak. Her başlığın sonunda **"Bizim projeye etkisi"** var.

---

## 1. Benzer sistemler: AI SDR (Sales Development Rep) agent'ları

| Proje | Ne yapıyor | Bizim için ders |
|---|---|---|
| **AgentSDR** (Kandid-ai/AgentSDR, MIT) | E-posta, LinkedIn, WhatsApp outreach + AI CRM + birleşik gelen kutusu; Docker+Postgres | **Tek müşteri bağlamı + birleşik inbox** fikri bizim "3 kanal tek bağlam" şartının birebir karşılığı |
| **Composio AI SDR-Kit** | 60+ CRM/satış entegrasyonu, çok kanallı kampanya orkestratörü | Kanal başına ayrı "tool", tek orkestratör |
| **SalesGPT** (filip-michalsky) | LangChain tabanlı, **aşama-farkında** (stage-aware) satış agent'ı; ayrı bir "stage analyzer" LLM zinciri bir sonraki aşamaya karar veriyor | **Satış aşamaları açık bir durum makinesi olmalı.** Zayıf yönü: analyzer aşama atlayabiliyor → biz geçişleri **kodla** kısıtlayacağız |
| **SolveaSDR / "Lead Sniper"** yazıları | sinyal → zenginleştirme → taslak → geri bildirim döngüsü; "agent izini süremediği veri üzerinde asla aksiyon almaz" | Her aksiyon bir olaya (`event_id`) ve bir kayda bağlanmalı → doğrulanabilirlik |
| **Vapi lead-qualification örneği** | Outbound sesli asistan; `permission_status, bant_budget, bant_authority, bant_need, bant_timeline, call_outcome` alanlarını yakalıyor | Sesli görüşmenin çıktısı **yapılandırılmış alanlar** olmalı (biz: ihtiyaç, bütçe hassasiyeti, rol, tercih kanalı, dil, itirazlar) |
| **Pipecat / LiveKit** | Açık kaynak gerçek zamanlı ses agent framework'leri | Case "AI-to-AI" ses diyor ve sandbox `/simulations` sağlıyor → bizim ses tarafımız **metin turları** olarak sandbox üzerinden; ağır ses altyapısına gerek yok |

**Bizim projeye etkisi:** Piyasadaki olgun sistemlerin ortak deseni: *sinyal/olay → bağlam toplama → LLM ile karar/taslak → deterministik doğrulama → aksiyon → CRM'e log*. Biz de bunu kuruyoruz.

## 2. Agentik mimari literatürü

### 2.1 Anthropic — "Building Effective Agents"
- **Workflow** (önceden tanımlı kod yolları) vs **Agent** (modelin kendi sürecini yönettiği) ayrımı; öneri: *en basit çözümle başla, karmaşıklığı ancak gerektiğinde ekle.*
- Desenler: **Routing** (girdiyi kategoriye göre farklı işleyiciye yolla), **Orchestrator–workers**, **Evaluator–optimizer** (biri üretir, biri değerlendirir).

**Etki:** Bizim döngü bir **hibrit**: olay yönlendirme (routing) ve kurallar **kodda**; "ne söylenmeli / hangi bilet uygun / müşteri evet dedi mi" kararları **LLM'de**. Mesaj gönderilmeden önce **deterministik değerlendirici** (evaluator) kontrol eder.

### 2.2 τ-bench (Sierra, ICLR 2025) ve τ²-bench
- Simüle kullanıcı + API + **domain politika belgesi** ile agent test ediyor; başarı, **konuşma sonunda veritabanı durumunun hedef duruma eşit olmasıyla** ölçülüyor.
- En iyi function-calling modeller bile görevlerin yarısından azını başarıyor; **pass^k** (aynı görevi k kez denemede hep başarma) çok düşük.

**Etki:** Bu hackathon'un sandbox puanlaması **τ-bench'in birebir aynısı** (gizli senaryolar + son durum: doğru teklif, tek sipariş, izinler). τ-bench'in dersi: **politikaya uyumu LLM'e bırakma**; tekrarlanabilirlik için kritik kararları deterministik yap.

### 2.3 Deterministik kapılar (guardrails) üzerine 2026 çalışmaları
- *"Reason Less, Verify More: Deterministic Gates…"* (arXiv 2607.07405): Her **yazma (mutating) tool çağrısı** çalışmadan önce saf fonksiyon (LLM'siz) kurallarla kontrol ediliyor; ret durumunda yapılandırılmış sebep agent'a dönüyor, agent yeniden planlıyor.
- *Policy-first permission layer* (arXiv 2603.18059): Prompt'la kısıtlamak sistem seviyesinde zorlamanın **yerini tutmaz**.
- **NOMOS** (arXiv 2610.11030): Yazılı politikaları bir kez deterministik kurallara derleyip çalışma anında LLM'siz kontrol.
- *"LLM-as-a-Judge Is Not an Oracle"* (arXiv 2609.02246): Kendini geliştiren agent'lar deterministik korkuluk ister.
- Pratik yazı (DEV, "How reliable are your AI agents"): LLM'in söylediği fiyatın sistem fiyatından saptığı vaka → çözüm: **fiyatı tool'da hesapla, oturum durumunda sakla, LLM metnindeki sayıları ona karşı doğrula.**

**Etki (doğrudan altın kurallara eşleşiyor):**
| Altın kural | Bizim deterministik kapı |
|---|---|
| Fiyat sunucudan gelir | Giden her mesajdaki tüm sayısal tutarlar regex ile çıkarılır; **son quote'taki veya liste fiyatlarındaki bir değere eşit değilse mesaj bloklanır**, LLM'e "fiyat yazma, `{{QUOTE}}` yer tutucusu kullan" denir. Fiyat metne **kod** tarafından enjekte edilir. |
| Garanti yok | Yasak ifade listesi (TR+EN: "garanti", "kesin yatırım", "guarantee", "we will match you"…) → blok + yeniden yazdırma |
| İzne saygı | Gönderimden önce lead'in `opt_out` kanalları kontrol edilir; opt-out kanala **istek hiç atılmaz** (deneme bile sayılıyor) |
| Onaysız sipariş yok | `orders/confirm` yalnızca: (a) müşterinin son mesajı LLM sınıflandırmasıyla **açık onay** VE (b) kural tabanlı onay sözcüğü kontrolü VE (c) geçerli quote_id varsa |
| Tekrar güvenli | Her yazmada deterministik `Idempotency-Key = sha256(lead_id + aksiyon + quote_id/event_id)`; işlenmiş `event_id`'ler kalıcı tabloda |

## 3. Satış simülasyonu / LLM satış benchmark'ları

| Çalışma | Not |
|---|---|
| **SalesLLM** (arXiv 2604.07054) | 1.805 çok turlu senaryo, `CustomerLM` kullanıcı simülatörü, satın alma niyeti sınıflandırıcıları |
| **SmartSalesBench** (arXiv 2610.12975) | **Müşteri direnci / itiraz** odaklı çok turlu benchmark |
| **Salesbot 2.0** (EMNLP 2025 Industry, Orange Polska) | 100 üretilmiş müşteri personası ile LLM kullanıcı simülatörü |
| **PrefBench / AgenticPay / AgoraBench** | Fiyat pazarlığı; LLM satıcıların insan tercihinden sapması |
| *"Lost in Simulation"* (arXiv 2601.17087) | LLM simüle kullanıcılar insanları her zaman iyi temsil etmez |

**Etki:** (1) Kendi **persona simülatörümüzü** (mock sandbox'ta) kurup 1.000 persona üzerinde toplu test koşacağız — sandbox'ın gizli senaryolarına karşı sigorta. (2) **İtiraz yönetimi** (fiyat, zaman, "ne kazanırım", "yurt dışındayım") açık bir modül olmalı. (3) Pazarlık literatürü: LLM'ler indirim vermeye meyilli → **indirim kararı asla LLM'de değil**, sadece sunucunun quote'unda.

## 4. Güvenilirlik: Idempotency & olay işleme

Kaynaklar (Svix, Hookdeck, Nylas, Prismatic, AWS Builder) ortak tavsiye:
- Sağlayıcının **event_id**'sini dedup anahtarı yap; **atomik** kaydet (unique constraint / `INSERT … ON CONFLICT DO NOTHING`).
- "Gördüm" diye işaretleyip yarıda çökersen olay kaybolur → **processing → done** durumlu kayıt.
- Aşağı akış çağrılarına **olay id + aksiyon adından türetilmiş deterministik anahtar** ver (aynı olay hep aynı anahtarı üretir).
- Payload hash'i son çare (timestamp değişince bozulur).
- Dedup deposu **kalıcı** olmalı (in-memory değil) → SQLite.

**Etki:** `agent/store.py` SQLite: `processed_events(event_id PK, status)`, `leads`, `orders(lead_id UNIQUE)` — **tek sipariş** kuralı DB seviyesinde de garanti.

## 5. Pazarlama araştırması — Diaspora Türk girişimciler

### 5.1 Hedef kitle gerçekleri
- **Endeavor Insight:** Türkiye dışında ~**400 Türk kökenli kurucu**; en büyük yoğunluk **Bay Area**, ardından **Berlin, Dubai**; kurucuların **%70+'sının Türkiye'de ekibi/operasyonu var.**
- Stanford TSA **Turkish Founders Summit**: 100 kişi kapasite, **Türkçe**, Luma'da 152 kayıt → kıtlık + topluluk aidiyeti çalışıyor.
- Silicon Valley Türk kurucu buluşmaları **onaylı kayıt** modeli kullanıyor → seçicilik = değer algısı.
- İstanbul Female Founders Breakfast: "talep yüksek", bilet devri → kıtlık + kalite.
- Platinumlist organizatör rehberi: materyaller **TR + EN iki dilli**, çok kanallı (sosyal, e-posta, basın).

### 5.2 Persona segmentasyonu (1.000 persona: 550 ABD / 350 AB-UK / 100 Diğer)
| Segment | Muhtemel motivasyon | Mesaj açısı | Kanal/zaman |
|---|---|---|---|
| ABD (Bay Area, NY) — kurucu/yatırımcı | Türkiye'ye ekip/pazar açma, maliyet avantajı, yetenek | "Türkiye'deki ekibinizi/pazarınızı tek günde büyütün", networking kalitesi | PT/ET iş saatleri; e-posta + WhatsApp |
| Avrupa/UK (Berlin, Londra, Amsterdam) | Yakınlık (3-4 saat uçuş), AB–Türkiye köprüsü | "Aynı gün dönüş mümkün", ortaklık/dağıtım | CET; **GDPR — izin metni kanal özelinde** |
| Diğer (Dubai, Körfez, Asya) | Bölgesel hub, yatırım fırsatları | Körfez–İstanbul sermaye köprüsü | GST vb. |
| Öğrenci / erken aşama | Fiyat hassas, öğrenme | Uygun bilet (sunucu teklifiyle) | WhatsApp |
| Yatırımcı / melek | Deal flow | Kurucu kalitesi, seçilmiş katılımcılar — **eşleşme garantisi yok, başvuru** | E-posta |

### 5.3 Satış/takip kadansı (Salesforce, Apollo, Outreach, Close, Unify)
- Etkili çok kanallı dizi **5–8 temas**; toplam sayıdan çok **kanalların koordinasyonu** önemli.
- Müşteri bir kanalda **etkileşime girince** otomatik diziden çıkar, **kişiselleştirilmiş takibe** geç.
- **Alıcının saat dilimi** ve izinli gönderim pencereleri; evrensel "en iyi gün" yok, test et.
- Çoğu satışçı 2. temastan sonra bırakıyor; cevaplar sıklıkla 5.–7. temasta geliyor.

### 5.4 Kanal kuralları (WhatsApp / GDPR)
- WhatsApp: son kullanıcı mesajından **24 saat** içinde serbest mesaj; dışında yalnız **onaylı şablon**; **opt-out'a anında uyum**; çok engellenme kalite puanını düşürür.
- AB kişileri için genel bir opt-in GDPR açısından yetersiz olabilir; **kanal-özel izin** gerekir.
- **Etki:** Kanal seçimi = (izinli mi?) ∧ (müşterinin tercih ettiği/son yanıt verdiği kanal mı?) ∧ (saat dilimi uygun mu?). Sandbox'ta "doğru kanaldan takip" bunu ölçüyor olmalı.

### 5.5 Kişiselleştirme kanıtları
- Kontrollü bir uplift çalışması bulunamadı; vendor rakamları (%40–63) doğrulanamıyor. SDR-Bench (2026 preprint) kişiselleştirmeyi "alıcıyla bilgi hizalaması" olarak tanımlıyor.
- **Etki:** Kişiselleştirmeyi **gerçek persona verisine dayalı** yapacağız (şehir, rol, sektör, ihtiyaç) — uydurma iltifat değil. Ölçüm: kendi simülasyonumuzda dönüşüm/ihlal metrikleri.

## 6. Araştırmadan çıkan tasarım ilkeleri (özet)

1. **Olay güdümlü hibrit agent**: kod orkestrasyonu + LLM karar noktaları (Anthropic patterns).
2. **Politika kodda, dil LLM'de**: altın kuralların hepsi deterministik kapı (τ-bench & guardrail literatürü).
3. **Rakam = sunucu**: LLM fiyat yazmaz; yer tutucu + kod enjeksiyonu + çıkış doğrulaması.
4. **Açık durum makinesi**: NEW → CALLED → QUOTED → FOLLOWING_UP → CONFIRMED / LOST / DO_NOT_CONTACT (SalesGPT dersi, atlama yok).
5. **Idempotency her yerde**: kalıcı event dedup + deterministik anahtarlar + DB unique (tek sipariş).
6. **Persona-aware pazarlama**: segment + dil + saat dilimi + kanal izni → mesaj açısı.
7. **Kendi 1.000-persona simülatörü** ile ölçek testi (gizli senaryolara karşı).
8. **Gözlemlenebilirlik**: her karar CRM notu + gerekçe (jüri "AI uygulaması" & "teknik derinlik" puanı).

## Kaynaklar
- Anthropic, Building Effective Agents — https://www.anthropic.com/engineering/building-effective-agents
- τ-bench — https://arxiv.org/abs/2406.12045 · "Lost in Simulation" — https://arxiv.org/pdf/2601.17087
- Deterministic Gates — https://arxiv.org/pdf/2607.07405 · Policy-first layer — https://arxiv.org/html/2603.18059v1 · NOMOS — https://arxiv.org/pdf/2610.11030 · LLM-as-a-Judge Is Not an Oracle — https://arxiv.org/pdf/2609.02246
- Fiyat doğrulama vakası — https://dev.to/greyisheepai/how-reliable-are-your-ai-agents-5dd9 · Guardian pattern — https://dev.to/guardlabs_team/i-lost-8000-overnight-to-a-hallucinating-trading-agent-heres-the-guardian-pattern-that-stops-it-11ok
- SalesLLM — https://arxiv.org/pdf/2604.07054 · SmartSalesBench — https://arxiv.org/pdf/2610.12975 · PrefBench — https://arxiv.org/abs/2605.22855 · AgenticPay — https://arxiv.org/html/2602.06008v1 · AgoraBench — https://arxiv.org/html/2602.10467v4 · Buy-and-Sell — https://arxiv.org/pdf/2511.17990 · Salesbot 2.0 — https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-industry.16.pdf
- SalesGPT — https://github.com/filip-michalsky/SalesGPT (forklar: https://github.com/yovonne/SalesGPT) · LangChain SalesGPT — https://js.langchain.com/docs/use_cases/autonomous_agents/sales_gpt
- AgentSDR — https://www.everydev.ai/tools/agentsdr · Composio AI SDR-Kit — https://composio.dev/blog/ai-sdr-kit-build-ai-sales-agents-with-app-integrations · Lead Sniper — https://dev.to/hunter_g_50e2ec233acd07b5/the-autonomous-lead-sniper-how-i-open-sourced-an-ai-outbound-sales-pipeline-8fb · AI SDR rehberi — https://dev.to/abmdev/how-to-build-an-ai-sdr-agent-11kd
- Pipecat — https://github.com/pipecat-ai/pipecat · Vapi lead qualification — https://docs.vapi.ai/assistants/examples/lead-qualification.md · Dograh vs LiveKit/Pipecat — https://blog.dograh.com/conversational-ai-for-sales-essential-guide-dograh-vs-livekit-pipecat/
- Idempotency — https://www.svix.com/resources/webhook-university/reliability/idempotency-and-deduplication/ · https://hookdeck.com/webhooks/guides/implement-webhook-idempotency · https://developer.nylas.com/docs/cookbook/use-cases/build/handle-duplicate-webhooks/ · https://prismatic.io/blog/how-do-i-make-webhook-processing-idempotent/
- Endeavor Türkiye International Network — https://endeavor.org/turkiye-international-network/ · Turkish Founders Summit — https://luma.com/jnf73xuc · Female Founders Breakfast — https://luma.com/opegmieu · Platinumlist — https://platinumlist.net/for-organisers/?p=86
- Kadans — https://www.salesforce.com/sales/cadence/ · https://www.apollo.io/insights/whats-the-ideal-cadence-for-a-multi-channel-outbound-sequence · https://outreach.io/resources/blog/email-cadence · https://help.close.com/docs/designing-a-cold-outbound-cadence · https://www.unifygtm.com/explore/multi-channel-cadence-blueprint-touch-counts-timing
- WhatsApp opt-in — https://developers.facebook.com/docs/whatsapp/overview/getting-opt-in · https://whatsappbusiness.com/policy/ · https://www.cm.com/blog/whatsapp-opt-in/
- Kişiselleştirme — https://www.preprints.org/manuscript/202606.1214 · https://learn.g2.com/interview-latane-conant-mass-outreach · https://www.octavehq.com/post/how-to-model-personas-and-use-cases-for-ai-personalization
