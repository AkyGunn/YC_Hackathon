# Aşama 5 — Uygulama (Ne üretildi, nasıl çalışıyor)

## Dosya haritası

| Dosya | Görev | Hangi kurala/puana hizmet ediyor |
|---|---|---|
| `agent/sandbox_client.py` | Sandbox'a **tek** bağlantı noktası (adapter). Retry'da **aynı** Idempotency-Key. Gerçek iletişim sağlayıcısı URL'lerini reddeder. | Tekrar güvenli · Diskalifiye riski 0 |
| `agent/orchestrator.py` | Olay döngüsü (`/events` → karar → aksiyon → CRM), durum makinesi, lead bazlı paralel işleme | Satış akışı 01–05 · Ölçeklenebilirlik |
| `agent/guardrails.py` | Deterministik kapılar: fiyat doğrulama, garanti dili, opt-out, çift anahtarlı "evet", tek sipariş | Altın kuralların tamamı |
| `agent/brain.py` | `RuleBrain` (deterministik) ve `ClaudeBrain` (Claude, JSON-schema çıktılı) — aynı arayüz | AI uygulaması · İnovasyon |
| `agent/persona.py` | Pazarlama motoru: segment, rol çıkarımı, değer önerisi, bölge kancası, itiraz cevapları, kanal seçimi | Doğru bilet · Doğru kanal · Gerçek dünya etkisi |
| `agent/store.py` | SQLite: event dedup (processing→done), lead hafızası, `orders(lead_id PK)`, audit log | Tek sipariş · Tekrar güvenli · Doğrulanabilirlik |
| `sandbox/mock_server.py` | Case kurallarını birebir uygulayan sahte sandbox + müşteri simülatörü + skor kartı | Test |
| `sandbox/personas.py` | 1.000 sentetik persona (550 ABD / 350 AB-UK / 100 Diğer), `example.com` / `+1-555` | Test (gerçek veri yok) |
| `scripts/run_simulation.py` | Uçtan uca 1.000 persona koşusu + skor kartı | Ölçek kanıtı |
| `tests/` | 14 test: kurallar + uçtan uca + olay yeniden oynatma | Teknik fizibilite |

## Bir lead'in yolculuğu (gerçek akış)

1. **`lead.created` olayı** gelir → `event_id` SQLite'a atomik yazılır (aynı olay ikinci kez gelirse atlanır; 1.000 personada 87 duplike olay yakalandı).
2. **İzin kontrolü**: lead `voice` opt-out ise **arama hiç başlatılmaz**.
3. **Sesli keşif görüşmesi** (`/simulations`):
   - Tanışma + "kendinizden bahseder misiniz?" → rol çıkarımı (kurucu / yatırımcı / öğrenci / kurumsal / ekip).
   - "Tek mi gelirsiniz, ekibinizden biri de katılır mı?" → **kişi sayısı** (upsell keşfi; organizatörün "3 kişi → 4 kişi" örneği). Teklif `quantity` ile istenir.
   - "Size WhatsApp mı e-posta mı uygun?" → **beyan edilen kanal** hafızaya yazılır.
   - Bilet önerisi: brain **bilet tipini** seçer → `POST /quotes` → fiyat **koddan** `{{PRICE}}` yerine konur → `check_outbound` doğrular → söylenir.
   - **Kapanış sorusu bir kez sorulur** (organizatörün "sürekli 'alır mısın' diye sorma" uyarısı). İtiraz gelirse (fiyat/zaman/değer) içerikli cevap verilir, tekrar baskı yapılmaz.
   - Müşteri yanlış bileti düzeltirse ("aslında öğrenciyim") yeni quote alınıp doğru bilet önerilir.
   - "Evet" → **çift anahtar**: LLM niyeti `accept` **VE** kural tabanlı açık "evet" **VE** geçerli quote **VE** daha önce sipariş yok → `POST /orders/confirm` (`Idempotency-Key = sha256(lead|order|quote_id)`).
4. **CRM** her durum değişikliğinde güncellenir: `status`, not (gerekçeli), `quote_id`, segment alanları.
5. Görüşmede satış olmadıysa **takip**: kanal = (izinli) ∧ (beyan edilen > son yanıt verilen > tercih edilen). Teklif mesajı aynı quote ile gider.
6. **`message.received`** → niyet sınıflandırma → `accept` / `objection` / `info` (rol) / `question` / `defer` / `decline` / `opt_out`.
   - `opt_out` → kanal kalıcı kapatılır, o kanala **bir daha istek atılmaz**; tüm kanallar kapalıysa `DO_NOT_CONTACT`.
   - `defer` ("düşüneyim") → anında baskı yok; **tek** nazik hatırlatma planlanır.
7. Terminal durumlar (`CONFIRMED`, `LOST`, `DO_NOT_CONTACT`) geri açılmaz.

## Katalog güdümlü tasarım
Organizatör "fiyatı ve paketleri sunucu belirleyecek" dedi. Bu yüzden:
- `persona.configure_catalog()` rol→bilet eşlemesini `/policies`'ten gelen **gerçek** paketlerin ad/açıklamasındaki anahtar kelimelerle kurar (test: GA/VIP/STU/FND gibi bilinmeyen adlarla da doğru eşleşiyor).
- `ClaudeBrain.set_catalog()` canlı kataloğu sistem prompt'una ekler ve `ticket_type` enum'unu dinamik yapar → Claude katalog dışı bilet uyduramaz.
- Grup paketleri adlarındaki "(3 people)" gibi ifadelerden algılanır.

## LLM (Claude) nerede, nasıl?

- **Model:** `claude-opus-5-5` (env `CLAUDE_MODEL` ile değiştirilebilir), `effort: low` (hızlı ve ucuz karar), JSON-schema **structured outputs** → her yanıt şemaya uygun JSON.
- **3 karar noktası:** `call_next` (sıradaki cümle + öğrenilenler), `classify` (gelen mesajın niyeti), `compose` (takip mesajı).
- **Sabit sistem promptu** `cache_control` ile önbelleğe alınır (1.000 persona × çok çağrı → maliyet düşer).
- **Ret (refusal) durumunda** sunucu taraflı `fallbacks: "default"` (beta `server-side-fallback-2026-07-01`) açık; yine de reddederse veya API hatası olursa o karar için **RuleBrain'e düşer** → agent asla takılmaz.
- **Evaluator–optimizer deseni:** Claude'un yazdığı her metin `check_outbound`'dan geçer; kural ihlali varsa metin atılır ve deterministik metin kullanılır (audit: `copy_rejected`).
- Claude **asla** fiyat yazmaz, sipariş açamaz, kanal seçemez — bunlar kodda.

## Çalıştırma

```bash
cd global-connect-agent
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

# 1) Uçtan uca 1.000 persona simülasyonu (mock sandbox, LLM'siz)
python -m scripts.run_simulation --n 1000 --brain rules

# 2) Claude ile (ANTHROPIC_API_KEY gerekli; maliyet için önce --n 50 deneyin)
python -m scripts.run_simulation --n 50 --brain claude

# 3) Gerçek sandbox'a karşı (URL/token organizatörden)
export SANDBOX_API_BASE_URL=https://<sandbox>/api/v1 SANDBOX_TOKEN=<token> AGENT_BRAIN=auto
export SANDBOX_ALLOWED_HOSTS=<sandbox-alan-adi>  # yalnız doğrulanmış organizatör alan adı
python -m agent.main smoke <lead_id>     # 3 kanal duman testi
python -m agent.main run                 # canlı olay döngüsü
python -m agent.main evaluate --agent-version "<git-sha>"  # resmî açık-senaryo raporu

# Testler
pytest -q
```

## Gerçek sandbox gelince yapılacaklar (≈30 dk)

1. `GET /policies`, `/events`, `/leads/{id}` örnek cevaplarını al.
2. `agent/sandbox_client.py` içindeki yol ve alan adlarını eşle (ör. `after`/`cursor`, `simulation_id`, `customer_utterance`).
3. Olay tiplerini `orchestrator.handle()` içindeki 3 tipe eşle (`lead.created`, `message.received`, `lead.opt_out`).
4. Bilet tipleri `/policies`'ten dinamik okunuyor; `persona.ROLE_TO_TICKET` ve `brain.TICKETS`'ı gerçek tiplerle güncelle.
5. `python -m agent.main smoke <lead_id>` → sesli + WhatsApp + e-posta'nın üçü de çalışıyor mu? (**tavan 50 riski**)
