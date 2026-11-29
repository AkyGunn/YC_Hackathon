# Global Connect — Diaspora AI Sales Agent

İstanbul'daki (kurgusal) bir startup etkinliğinin biletini, dünyadaki Türk girişimcilere **sesli görüşme + WhatsApp + e-posta** üzerinden, **tek müşteri bağlamıyla** satan olay güdümlü AI satış agent'ı.

> "En çok konuşan agent değil; **doğrulanabilir ticari sonuç** üreten agent kazanır."

📁 **Google Drive (PDF, slaytlar, videolar):** https://drive.google.com/drive/folders/1bKNRFRbE7REdfEEHaaumaksWrnaPyr90?usp=sharing

## Ekip için başlangıç (5 dakika)

```bash
git clone git@github.com:koesan/YC_Hackathonu.git && cd YC_Hackathonu
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q                 # her şey yolunda mı? (model gerekmez)
.venv/bin/python -m webui.app                 # test paneli → http://127.0.0.1:8090
```

- Yerel LLM için [Ollama](https://ollama.com) + `ollama pull hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M` (bu makinedeki 4 GB GPU için seçildi). `rules` yalnız deterministik test aracıdır; üretimde satış dili yazmaz.
- **Nereden başlamalı:** [`DURUM.md`](DURUM.md) (neredeyiz, sıradaki işler, geri alma) → [`docs/08_GEREKSINIM_UYUMU.md`](docs/08_GEREKSINIM_UYUMU.md) (case maddeleri → kod) → panelde **Canlı Konuşma**.
- ⚠️ **Organizatör API'sinin kullanım hakkı sınırlı.** Otomatik testler tamamen yereldeki sahte sandbox'ta (`sandbox/mock_server.py`) çalışır. Gerçek sandbox’a yalnızca panelde açık onayla seçilmiş tek lead üzerinde bağlanın; anahtarları **asla** Git’e, `.env` dosyasına veya sohbet kaydına koymayın.
- Çalışma düzeni: her iş için ayrı dal açın (`git switch -c isim/konu`), bitince Pull Request ile `main`'e alın; `pytest -q` geçmeden birleştirmeyin.

## Mimari tek bakışta

```
/events ──▶ dedup(event_id) ──▶ router ──▶ durum makinesi ──▶ brain (yerel LLM | seçili API)
                                                      │                 │ yalnızca: ne söylenmeli / niyet ne / hangi bilet
                                                      ▼                 ▼
                                       deterministik kapılar (fiyat=quote, garanti yok, opt-out, çift-anahtar evet, tek sipariş)
                                                      │
                        /simulations · /quotes · /messages · /orders/confirm · /leads  (Idempotency-Key)
```

- **LLM dil ve yargı için, kod kurallar için.** Fiyatı hiçbir zaman LLM yazmaz (`{{PRICE}}` → sunucu quote'u).
- **Tek sipariş** üç katmanda: guardrail + SQLite `orders(lead_id PK)` + deterministik Idempotency-Key.
- **1.000 persona** paralel işlenir (lead bazlı sıralı, lead'ler arası paralel).

## Sonuçlar (mock sandbox, 1.000 persona)
0 kural ihlali · 0 çift sipariş · siparişlerin %100'ü doğru biletle · beyan edilen kanaldan takip %100 · ~47 sn.
Ayrıntı ve dürüst sınırlamalar: [`docs/06_TEST_SONUCLARI.md`](docs/06_TEST_SONUCLARI.md)

## Hızlı başlangıç

Yerel AI için önce `YC_Hackathon_Local_AI` klasöründe `./start.ps1` komutuyla CLI
servisini başlatın. Ana uygulama `LOCAL_AI_URL` (varsayılan
`http://127.0.0.1:8765`) üzerinden beyin ve yerel model isteklerini bu servise yollar.
Servis penceresi açık kalmalıdır.

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
ollama pull hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M       # üretim yerel LLM'i

python -m webui.app                                    # TEST PANELİ → http://127.0.0.1:8090
pytest -q                                              # birim + uçtan uca testler (model kullanmaz)
python -m scripts.run_persona_tests --brain local      # 12 persona, yerel model (~15-30 dk)
python -m scripts.run_persona_tests --brain rules --customer rules   # akışı saniyeler içinde kontrol
python -m scripts.run_simulation --n 1000 --brain rules              # 1.000 persona ölçek testi

# API (kredi harcar — yalnızca hazır olunca)
ANTHROPIC_API_KEY=... python -m scripts.run_persona_tests --brain claude_v1
ANTHROPIC_API_KEY=... python -m scripts.run_persona_tests --brain claude_v2
OPENAI_API_KEY=... OPENAI_MODEL=gpt-4.1-mini python -m scripts.run_persona_tests --brain openai --customer rules --personas p01,p03

# gerçek sandbox: önce panelde salt-okunur bağlantı kontrolü yapın.
# Ayrıntılı ve güvenli tek-oturum akışı: docs/REAL_SANDBOX_RUNBOOK.md
```

## Gerçek organizer sandbox’ı ile canlı test

Panel yalnız `127.0.0.1` üzerinde çalışır. **Ayarlar** ekranına yeni üretilmiş
`sbx_team_...` takım anahtarını girin; anahtar sadece panel işleminin belleğinde tutulur.
İlk adım olan **Salt-okunur kontrol**, sadece `GET /event`, `GET /tickets` ve
`GET /campaigns` yapar.

Ardından **Canlı Demo → Gerçek sandbox AI↔AI** ekranında:

1. Takımın izinli CRM lead’lerinden birini seçin.
2. İsterseniz o lead’e bağlı açık değerlendirme senaryosunu seçin; ekran uyumsuz lead/senaryo çiftini göstermez.
3. Her izinli lead için mevcut olan **Serbest AI↔AI smoke testi** ile senaryosuz, tek konuşma da başlatabilirsiniz.
4. Açık onaydan sonra yerel LLM ajanı konuşur; sentetik müşteri yanıtları organizer sandbox’tan gelir. Sesli, e-posta ve WhatsApp olayları panelde canlı görünür. Yanıt gecikirse durum **Yanıt bekleniyor** olur; konuşma kendiliğinden başarılı sayılmaz ve yalnız **Oturumu durdur** ile kapatılır.

Bu son adım sandbox durumunu değiştirebilir: simülasyon, CRM notu, sunucu kaynaklı quote ve izinli takip mesajı oluşabilir. Yanıt yoksa 24 saat sonrası için tek takip görevi kaydedilir; süreç açık kalırsa yalnız izinli alternatif yazılı kanalda en fazla iki nazik takip uygulanır. Gerçek müşteriye iletişim kurulmaz. Tam prosedür: [Gerçek Sandbox Çalıştırma Kılavuzu](docs/REAL_SANDBOX_RUNBOOK.md).

### Test panelinde neler var?
| Sekme | Ne işe yarar |
|---|---|
| Genel Bakış | Ajanın ne yaptığı, gereksinim durumu, son test özeti |
| Gereksinimler | Case'deki 31 madde → nasıl karşılandığı, kodda nerede, seçili koşudaki kanıt; birim testlerini çalıştırma |
| Canlı Demo | Yerel persona demosu: izle veya müşteriyi kendin oyna. Gerçek sandbox modu: izinli lead + açık senaryo/serbest smoke testi ile canlı AI↔AI akışını izle |
| Test Sonuçları | Yeni test başlat (canlı log), her personanın tüm konuşması + ajanın kararları |
| Karşılaştırma | Ajan sürümleri (rules / local / claude_v1 / claude_v2 / openai) yan yana: geçen, doğru satış, gelir, ihlal |
| Nasıl Çalışır | Akış, sürümler, komutlar, bilinen sınırlar |

Her terimin yanındaki **?** işaretinin üzerine gelince açıklaması açılır. Tüm koşular `runs/<zaman>_<ajan>_<müşteri>/`
altına da kaydedilir (`report.md` + persona başına okunabilir konuşma).

| Env | Varsayılan | Açıklama |
|---|---|---|
| `SANDBOX_API_BASE_URL` | `http://127.0.0.1:8000` | Sandbox API adresi; gerçek URL için `/api/v1` ile bitmeli |
| `SANDBOX_ALLOWED_HOSTS` | – | Ek, açıkça doğrulanmış test alanları için dar host allow-list; yayımlanan organizer sandbox alan adı istemcide sabit allow-list’tedir |
| `SANDBOX_TOKEN` | – | Bearer token |
| `AGENT_BRAIN` | `local` | `local` · `auto` · `openai` · `claude_v1` · `claude_v2` — üretimde varsayılan yerel LLM'dir; `rules` yalnız test komutlarındadır |
| `OPENAI_MODEL` | `gpt-4.1-mini` | `openai` seçildiğinde kullanılan model |
| `LOCAL_MODEL` | `hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M` | Ollama modeli |
| `CLAUDE_MODEL` | `claude-opus-5-5` | Model |
| `CLAUDE_EFFORT` | `low` | Claude effort |
| `AGENT_WORKERS` | `2` | Başlangıç paralelliği; `429`/`TEAM_BUSY` gözlemlenmeden yükseltilmemeli |
| `AGENT_DB` | `agent_state.sqlite3` | Kalıcı durum |
| `LOCAL_AI_URL` | `http://127.0.0.1:8765` | Ayrı Local AI CLI servisinin adresi |

## Aşama raporları
| # | Dosya | İçerik |
|---|---|---|
| 1 | [docs/01_BELGE_ANALIZI.md](docs/01_BELGE_ANALIZI.md) | PDF, fotoğraflar, video kareleri — ne isteniyor |
| 2 | [docs/02_VIDEO_TRANSKRIPT.md](docs/02_VIDEO_TRANSKRIPT.md) | Local Whisper transkripti ve sözlü ipuçları (ham metinler: `docs/transcripts/`) |
| 3 | [docs/03_ARASTIRMA.md](docs/03_ARASTIRMA.md) | Benzer sistemler, agentik mimari, satış/pazarlama araştırması (kaynaklı) |
| 4 | [docs/04_PROJE_PLANI.md](docs/04_PROJE_PLANI.md) | Mimari, teknoloji seçimi, zaman planı, riskler |
| 5 | [docs/05_UYGULAMA.md](docs/05_UYGULAMA.md) | Kod haritası, akış, Claude kullanımı, gerçek sandbox'a geçiş |
| 6 | [docs/06_TEST_SONUCLARI.md](docs/06_TEST_SONUCLARI.md) | Testler, 1.000 persona sonuçları, sınırlamalar |
| 7 | [docs/07_LOCAL_LLM_TEST_PLANI.md](docs/07_LOCAL_LLM_TEST_PLANI.md) | Yerel model seçimi, 3 ajan sürümü, 12 persona, bulunan sorunlar ve düzeltmeler |
| 8 | [docs/08_GEREKSINIM_UYUMU.md](docs/08_GEREKSINIM_UYUMU.md) | Case gereksinimleri → kod → kanıt eşlemesi |

## Güvenlik
Tüm müşteriler sentetiktir (`example.com`, `+1-555-xxxx`). Kodda gerçek SMS/WhatsApp/e-posta SDK'sı yoktur; `SandboxClient` Twilio/Meta/SendGrid vb. adresleri reddeder.
