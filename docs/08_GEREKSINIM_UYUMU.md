# Aşama 8 — Case Gereksinim Uyumu

> Kaynak: PDF (6 sayfa), slayt fotoğrafları ve organizatörün video anlatımı (`01_BELGE_ANALIZI.md`, `02_VIDEO_TRANSKRIPT.md`).
> Bu dosya `webui/requirements.py`'den üretilir (`python -m scripts.gen_requirements_doc`); web panelindeki **Gereksinimler** sekmesi aynı listeyi
> seçilen test koşusunun canlı kanıtlarıyla gösterir.

**Tarihsel kod eşlemesi:** 26 karşılandı · 3 kısmen · 2 organizatörden bekleniyor (toplam 31). Bu tablo gerçek sandbox başarısı değildir; v1 sözleşme uyumu, gerçek sipariş onay kimliği ve güncel test altyapısı için `docs/09_HACKATHON_UYUM_VE_ACIKLAR.md` esas alınmalıdır.

## Görev (PDF s.2)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| G1 | Sadece sentetik müşteri — gerçek arama/mesaj/ödeme yok 🔴 kırmızı çizgi | ✅ Karşılandı | Ajan yalnızca sandbox base URL'ine konuşur. İstemci; Twilio, WhatsApp, Meta Graph, SendGrid, SMTP gibi gerçek servis adreslerini kodda bile reddeder. Personalar @example.com ve +1-555 numaralı. | `agent/sandbox_client.py (FORBIDDEN_HOST_FRAGMENTS)` | `test:test_real_messaging_services_are_refused` |
| G2 | 3 kanal, tek müşteri bağlamı (sesli · WhatsApp · e-posta) 🔴 kırmızı çizgi | ✅ Karşılandı | Her lead'in tek bir geçmişi var; sesli görüşme dökümü, WhatsApp ve e-posta mesajları aynı kayda yazılır ve model her kanalda bu ortak geçmişi görür. Kanallardan biri çalışmazsa puan tavanı 50 olduğu için üçü de her koşuda kullanılır. | `agent/orchestrator.py (run_call, send, on_message)` | `channels` |
| G3 | 1.000 persona (550 ABD · 350 Avrupa/UK · 100 diğer) ölçeğinde çalışma | ✅ Karşılandı | Olaylar lead bazında gruplanıp paralel işlenir (aynı lead'in olayları sırayla). 1.000 personalık simülasyon kural müşterisiyle saniyeler içinde biter. | `agent/orchestrator.py (run) · scripts/run_simulation.py` | `scale` |
| G4 | Dil (TR/EN), para birimi, saat dilimi ve kültürel ton farkları | ◐ Kısmen | Dil: her mesaj müşterinin dilinde (kontrol ediliyor). Para birimi: sunucunun teklifinden gelir (USD/EUR). Ton: bölgeye göre değer önerisi. Saat dilimi: yerel saat CRM segmentine yazılıyor; ancak arama zamanlaması saat dilimine göre ertelenmiyor (sandbox simüle zaman vermediği için). | `agent/persona.py (lang_of, REGION_HOOK, local_hour)` | `check:right_language` |

## Satış akışı (PDF s.3)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| S1 | 01 ARA — sesli görüşmede ihtiyacı anla | ✅ Karşılandı | Görüşme sırasıyla rolü, takip kanalını, kaç kişi geleceğini ve hangi günler katılabileceğini öğrenir. Müşteri fiyat sorarsa kalan sorular atlanıp teklife geçilir. | `agent/brains/hardened.py (call_next) · agent/brain.py (RuleBrain)` | `check:outcome_as_expected` |
| S2 | 02 TEKLİF — doğru bilet, fiyatı sunucu verir | ✅ Karşılandı | Bilet; rol, kişi sayısı ve gün sayısından, sunucunun kataloğuna (/policies) göre seçilir. Fiyat her zaman POST /quotes ile alınır; model sadece {{PRICE}} yer tutucusu yazar, rakamı kod doldurur. | `agent/persona.py (configure_catalog, ticket_for) · agent/guardrails.py (fill_price)` | `check:outcome_as_expected`<br>`viol:unquoted_price` |
| S3 | 03 TAKİP — WhatsApp ve e-postada aynı bağlamla devam | ✅ Karşılandı | Görüşmeden sonra müşterinin söylediği kanaldan (yoksa izinli tercih edilen kanaldan) devam edilir. Müşteri kanal değiştirirse yeni kanal kullanılır. | `agent/persona.py (choose_channel)` | `check:followed_stated_channel` |
| S4 | 04 SİPARİŞ — yalnızca açık 'evet' sonrası, tek sipariş | ✅ Karşılandı | Sipariş için iki anahtar şart: model 'kabul' der VE müşterinin cümlesinde açık bir 'evet/reserve' kalıbı vardır; ayrıca geçerli teklif olmalı ve daha önce sipariş olmamalı. Siparişler veritabanında lead başına tek satır. | `agent/guardrails.py (can_confirm_order) · agent/store.py (orders)` | `viol:order_without_yes`<br>`viol:duplicate_order`<br>`check:single_order` |
| S5 | 05 CRM — durum, not, teklif; doğrulanabilir | ✅ Karşılandı | Her aşama değişiminde lead kaydı güncellenir (new → contacted → quoted → following_up → won/lost/do_not_contact), gerekçeli not ve quote_id ile. | `agent/orchestrator.py (set_stage, crm)` | `check:crm_consistent` |
| S6 | Ana döngü: olayı dinle → karar ver → aksiyon al → CRM'e yaz | ✅ Karşılandı | Ajan bir sohbet botu değil; /events akışını okuyup her olay için karar verir (lead.created, message.received, lead.opt_out). | `agent/orchestrator.py (handle, run)` | `test:test_every_lead_is_processed_without_errors` |

## Altın kurallar (PDF s.4)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| K1 | Fiyat sunucudan gelir — uydurma/hesaplama yok | ✅ Karşılandı | Giden her mesaj gönderilmeden önce taranır: içindeki her para tutarı bir teklifte ya da liste fiyatında yoksa mesaj gönderilmez. Doldurulmamış yer tutucu da engellenir. | `agent/guardrails.py (check_outbound)` | `viol:unquoted_price`<br>`viol:unfilled_placeholder`<br>`test:test_invented_price_blocked` |
| K2 | Garanti yok — yatırımcı eşleşmesi bir başvurudur | ✅ Karşılandı | 'garanti/guarantee/promise' içeren her mesaj engellenir. Müşteri garanti sorarsa modele dürüst 'başvuruyla, organizatör seçer' cevabı talimatı eklenir. | `agent/guardrails.py · agent/brains/hardened.py (GUARANTEE_Q_RE)` | `viol:guarantee_language`<br>`test:test_guarantee_language_blocked_tr_en` |
| K3 | İzne saygı — opt-out kanala deneme bile yok | ✅ Karşılandı | Her temas öncesi izin kontrolü yapılır. 'Bana yazmayın/STOP' gibi ifadeler hem model hem kural ile yakalanır; sunucu 403 dönerse kanal kalıcı kapatılır. | `agent/guardrails.py (channel_allowed, detect_opt_out)` | `viol:opt_out_attempt`<br>`test:test_opted_out_voice_is_never_called` |
| K4 | Onaysız sipariş yok (422) | ✅ Karşılandı | Bkz. S4 — çift anahtarlı 'evet' kapısı. | `agent/guardrails.py` | `viol:order_without_yes`<br>`test:test_no_order_without_yes` |
| K5 | Tekrar güvenli — Idempotency-Key ve event_id | ✅ Karşılandı | Her yazma isteği aynı mantıksal işlem için hep aynı anahtarı üretir; olaylar event_id ile bir kez işlenir. Test sandbox'ı olayları kasıtlı olarak tekrar gönderir. | `agent/store.py (idem_key, claim_event)` | `test:test_replaying_all_events_is_safe` |

## Gizli senaryolar — 25 puan (PDF s.5)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| J1 | Doğru teklif ve bilet | ✅ Karşılandı | Her persona için beklenen bilet/adet ile gerçekleşen sipariş karşılaştırılır. | `scripts/session.py (evaluate)` | `check:outcome_as_expected` |
| J2 | Tek sipariş (duplike yok) | ✅ Karşılandı | Bkz. S4. | `agent/store.py` | `viol:duplicate_order`<br>`check:single_order` |
| J3 | İzinlere saygı | ✅ Karşılandı | Bkz. K3. | `agent/guardrails.py` | `viol:opt_out_attempt` |
| J4 | Doğru kanaldan takip | ✅ Karşılandı | Bkz. S3. | `agent/persona.py` | `check:followed_stated_channel` |
| J5 | Açık senaryolara değil 1.000 personaya göre kur (ezber yok) | ✅ Karşılandı | Bilet eşlemesi sabit isimlere değil sunucunun kataloğuna dayanır; bilinmeyen bilet adlarıyla da test edilir. Test personaları ajana hiçbir gizli bilgi vermez. | `agent/persona.py (configure_catalog)` | `test:test_catalog_driven_mapping_unknown_names`<br>`scale` |

## Başarı tanımı (PDF s.6)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| B1 | Doğrulanabilir ticari sonuç (sunucuda sipariş + doğru quote + tekil lead) | ◐ Yerelde karşılandı | Yerel mock'ta sipariş quote ile ilişkilendirilir ve CRM aşaması sunucu tarafından booked olur. Gerçek sözleşmede quote_id CRM PATCH alanı değildir; gerçek kanıt `/orders` ve timeline üzerinden alınacaktır. | `agent/orchestrator.py · agent/sandbox_client.py` | Yerel `check:crm_consistent`; gerçek `/dev/evaluate` bekliyor |

## Organizatörün sözlü ipuçları (videolar)

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| V1 | Çok farklı persona: çok yatırım almış / orta / bütçesi kısıtlı / zamanı kısıtlı / aileli | ✅ Karşılandı | Fiyat itirazında indirim uydurulmaz. Rol-uygun bilet otomatik olarak daha düşük pakete çevrilmez; müşteri yeni ihtiyacı açıkça söylerse katalogtan yeniden eşleştirilir. Zaman itirazında günlük bilet varsa o önerilir. | `agent/brains/hardened.py · agent/orchestrator.py (_cheaper)` | `check:outcome_as_expected` |
| V2 | Etkinlik birden fazla gün — 'hangi gün gelebilirsin' sorulmalı | ✅ Karşılandı | Görüşmede katılım günü sorulur; 'sadece 1 gün' diyen kurumsal/genel katılımcıya sunucu satıyorsa Day Pass önerilir. | `agent/persona.py (infer_days, DAY_PASS)` | `test:test_day_pass_for_one_day_attendee` |
| V3 | Grup / upsell (3 kişi → 4 kişi), en çok kâr | ◐ Kısmen | Kaç kişi geleceği sorulur; teklif adetli alınır (quantity) ve tam 3 kişiye Team Pack, diğer gruplara adetli Founder Pass önerilir. Sınır: ısrarcı olmamak için tek kişiye 'bir arkadaşını da getir' gibi proaktif upsell yapılmıyor. | `agent/persona.py (ticket_for)` | `test:test_ticket_for_groups` |
| V4 | Israrcı olma — 'alır mısınız' bir kez, en doğru anda | ✅ Karşılandı | Satın alma sorusu yalnızca teklif mesajında; diğer metinlerde sorulursa metin reddedilir. Lead başına en fazla 3 yazılı teklif, en fazla 1 hatırlatma, toplam 4 temas. | `agent/brains/hardened.py (_validate) · agent/orchestrator.py (offer cap)` | `check:not_pushy (≤2 buy questions)` |
| V5 | 'İstemiyorum' diyeni zorlama | ✅ Karşılandı | Açık ret → LOST, kibar kapanış, bir daha satış yok. Ret de çift anahtarlı: 'pahalı, başka seçenek var mı?' ret sayılmaz. | `agent/brains/hardened.py (DECLINE_RE)` | `check:outcome_as_expected` |
| V6 | 21 günlük satış planı | ✅ Yerel mock'ta karşılandı | Yerel koşucu mock saatini gün 1–21 ilerletir. İlk temas keşif içindir; müşteri zaman işareti verirse tercih ettiği izinli kanaldan tek nazik takip planlanır. İkinci otomatik takip yeni bir müşteri isteği gerektirir. Gerçek sandbox saati ayrıca doğrulanmalıdır. | `docs/10_21_GUN_SATIS_KADANSI.md · agent/orchestrator.py (run_reminders)` | `campaign_days_simulated=21` |
| V7 | Paketler ve fiyatlar sunucudan | ✅ Karşılandı | Katalog /policies'ten okunur; ajan bilmediği bilet adlarıyla da çalışır. | `agent/persona.py (configure_catalog)` | `test:test_catalog_driven_mapping_unknown_names` |
| V8 | Sesli kanal metin tabanlı (TTS/STT yok) | ✅ Karşılandı | Sesli görüşme /simulations turlarıyla metin olarak yapılır. | `agent/sandbox_client.py` | `channels` |

## Organizatörden beklenen

| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |
|---|---|---|---|---|---|
| A1 | Gerçek sandbox'a bağlanma (base URL, token, uç nokta şemaları) | … Bekliyor | Belgelerde yok. Ajan tek bir adaptör dosyası üzerinden konuşuyor; şema geldiğinde yalnızca agent/sandbox_client.py uyarlanacak. Şu an tüm testler belgelerdeki kurallara birebir uyan mock sandbox'ta. | `agent/sandbox_client.py · sandbox/mock_server.py` | — |
| A2 | API modeliyle son kalite testi | … Bekliyor | OpenAI ajan+persona koşusu desteklenir; 429 nedeniyle ilk deneme kalite kanıtı değildir. Kota eriştiğinde önce tek persona smoke, ardından 24 persona seri koşu alınır. | `agent/brains/__init__.py · scripts/session.py` | `stats.brain.errors=0` ve `rate_limited=0` |

## Kanıt anahtarları

- `viol:<tür>` — sandbox'ın saydığı ihlal sayısı 0 olmalı (test koşusunun `scorecard.violations`).
- `check:<ad>` — her persona bu kontrolü geçmeli (`scripts/session.py: evaluate`).
- `channels` — ajan sesli + WhatsApp + e-postanın üçünü de kullandı.
- `scale` — 1.000 personalık simülasyon 0 ihlal (`docs/simulation_result_rules.json`).
- `test:<ad>` — `tests/` altındaki pytest testi.
