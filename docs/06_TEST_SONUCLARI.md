# Aşama 6 — Test ve Simülasyon Sonuçları

> Bu dosyadaki sayılar önceki mock sürümünün tarihsel sonuçlarıdır. Güncel teslim durumu için `docs/09_HACKATHON_UYUM_VE_ACIKLAR.md` ve `DURUM.md` esas alınmalıdır: v1 sözleşme adaptörü sonradan değişti, gerçek HTTP smoke koşusu çalıştı ancak kural ajanı 0/1 geçti; bu ortamda tam pytest paketi Starlette TestClient beklemesi yüzünden tamamlanmadı.

## Birim + uçtan uca testler
`pytest -q` → **18/18 geçti**

| Test | Doğruladığı |
|---|---|
| `test_price_placeholder_filled_from_quote` | Fiyat yalnız quote'tan, kodla yazılıyor |
| `test_invented_price_blocked` | "$299", "sadece 315", "299 dolar" gibi uydurma rakamlar bloklanıyor |
| `test_guarantee_language_blocked_tr_en` | TR/EN garanti dili bloklanıyor |
| `test_explicit_yes_double_key` | "OK, fair enough" / "Tamam, anlaşılır" / "düşüneyim" **evet sayılmıyor** |
| `test_order_gate` | LLM evet + kural evet + quote + önceki sipariş yok → ancak o zaman sipariş |
| `test_opt_out_detection_and_channel_gate` | TR/EN opt-out cümleleri, kanal kapısı |
| `test_full_run_no_violations` | Her 5 olayda bir duplike teslimatla tam koşu: 0 ihlal, 0 çift sipariş |
| `test_replaying_all_events_is_safe` | Cursor sıfırlanıp **tüm olaylar yeniden oynatılınca** yeni sipariş/mesaj **oluşmuyor** |
| `test_opted_out_voice_is_never_called` | Ses opt-out'lu lead'ler hiç aranmıyor |
| `test_no_order_without_yes` | "Hmm, maybe." → sipariş yok |
| `test_party_size`, `test_ticket_for_groups` | "2 kişi", "dört kişi" → quantity; 3 kişi → Team Pack |
| `test_catalog_driven_mapping_unknown_names` | Bilet adları tamamen farklı bir katalogda da (GA/VIP/STU/FND) rol→bilet eşlemesi doğru |
| `test_role_inference_tr_en` | TR/EN rol çıkarımı |

## 1.000 persona simülasyonu (RuleBrain, mock sandbox)

`python -m scripts.run_simulation --n 1000` → `docs/simulation_result_rules.json`

| Metrik | Seed 42 | Seed 101 | Seed 202 |
|---|---|---|---|
| Sipariş | 865 | 868 | 839 |
| Doğru bilet **ve doğru kişi sayısı** ile sipariş | **865/865** | **868/868** | **839/839** |
| Grup alıcı (2 kişi) → doğru adetle sipariş | 92/107 | 74/78 | 77/86 |
| CRM `won` + doğru `quote_id` | 865/865 | — | — |
| Çoklu siparişli lead | **0** | **0** | **0** |
| Kural ihlali (fiyat, garanti, opt-out denemesi, onaysız sipariş) | **0** | **0** | **0** |
| Beyan edilen kanaldan takip | **182/182** | **186/186** | **226/226** |
| Dil uyumsuzluğu | 0 | 0 | 0 |
| Yakalanan duplike olay | 85 | 84 | 88 |
| Gelir (seed 42) | $266.055 + €124.088 | — | — |
| Süre (1.000 lead, 16 worker) | ~45–55 sn | ~44 sn | ~45 sn |

(Grup alıcılardan sipariş vermeyenler, simülatörde satın alma isteği düşük personalar — yanlış adetle verilmiş sipariş yok.)

## Dürüst değerlendirme — bu sayılar neyi kanıtlar, neyi kanıtlamaz?

- ✅ **Kanıtladığı:** Mekanik doğruluk. Altın kurallar (fiyat, garanti, izin, onaysız sipariş, idempotency), tek sipariş, doğru kanal ve ölçekte (1.000 lead, paralel) kararlılık. Bunlar sandbox'ın ölçtüğü 25 puanın **kural** kısmı.
- ⚠️ **Kanıtlamadığı:** Gerçek dönüşüm oranı. Müşteri simülatörünü **biz yazdık**; %84–87'lik dönüşüm, kendi yazdığımız kurallı müşteriye karşı alınmış bir sonuç. Organizatörün gizli senaryoları farklı davranacaktır (pazarlık, grup bileti, tarih kısıtı, karmaşık itiraz).
- ⚠️ **ClaudeBrain** canlı API ile koşturulmadı (ortamda API anahtarı yok). İstek şekli (beta başlığı, `fallbacks`, JSON-schema çıktı, cache) SDK'nın sahte transport'u üzerinden doğrulandı. Hackathon'da `--n 50 --brain claude` ile ilk iş olarak denenmeli.
- 💰 **Maliyet tahmini (ClaudeBrain, 1.000 persona):** lead başına ~8–12 çağrı → ~10.000 çağrı. Önbellekli sistem promptuyla kabaca onlarca dolar düzeyinde. Bütçe sıkışırsa hibrit mod: görüşme RuleBrain, sınıflandırma + mesaj Claude.

## Gizli senaryolara karşı önerilen ek testler (sandbox açılınca)

1. Müşteri **grup/pazarlık** yapıyor ("4 kişi gelirsek?") → quote `quantity` ile isteniyor (uygulandı); sandbox indirim/pazarlık endpoint'i sunuyorsa adapter'a ekle.
2. Müşteri **bir kanalda opt-out olup** diğerinden yazıyor → sadece izinli kanaldan cevap.
3. Aynı olay **3 kez** geliyor → tek aksiyon.
4. Müşteri "evet ama Standard olsun" → teklif değişince **yeni quote** + o quote ile sipariş.
5. Ağ hatası sipariş sırasında → retry aynı key ile, çift sipariş yok.
