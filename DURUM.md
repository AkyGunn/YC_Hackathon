# Proje Durum Günlüğü (nerede kaldık / nereden geri alınır)

Her önemli adım bir git commit'i ve gerekiyorsa bir **tag** ile işaretlenir. Geri dönmek için:
```bash
git log --oneline            # commit listesi
git tag -n                   # işaretli kilometre taşları
git checkout <tag>           # o duruma bakmak için (salt okunur)
git switch -c kurtar <tag>   # o durumdan yeni dal açıp devam etmek için
```

---

## Kilometre taşları

### ✅ M0 — `v0-baseline` (ilk commit)
**Ne var:**
- Belge analizi, video transkripti, araştırma, plan, uygulama ve test raporları (`docs/01…06`).
- Olay güdümlü satış agent'ı (`agent/`): sandbox adapter, deterministik kapılar, durum makinesi, persona/pazarlama motoru.
- Karar motorları: `RuleBrain`, yerel Ollama, Claude ve OpenAI. Ücretli API motorları ekli ancak bu depoda canlı API ile çalıştırılmadı.
- Mock sandbox + kural tabanlı müşteri simülatörü (1.000 persona), 18 test.

**Bilinen sınırlamalar:**
- Müşteri simülatörü kural tabanlı ve agent'ı biz yazdık → dönüşüm oranı anlamlı değil.
- Gerçek sandbox şeması yok.

### ✅ M1 — `v1-local-test-infra`
- Güçlendirilmiş beyin (`agent/brains/`): `local` (Ollama) ve `claude_v2` aynı kodu kullanır; `claude_v1` dokunulmadan duruyor.
- 12 elle yazılmış persona + yerel modelin oynadığı müşteri (gizli gerçek kodla zorlanır).
- Her koşu `runs/` altına adım adım kaydediliyor; ilk web paneli.
- Yerel model seçimi: `qwen3:4b-instruct-2507-q4_K_M` (gerekçe `docs/07`).

### ✅ M2 — panel yeniden tasarım, canlı konuşma, gereksinim uyumu (`v2-live-and-requirements`)
- Web paneli baştan: Genel Bakış · Gereksinimler · Canlı Konuşma · Test Sonuçları · Karşılaştırma · Nasıl Çalışır; her terimde "?" açıklaması.
- **Canlı konuşma:** persona seç → ajan ↔ persona (yerel model) izle **veya personanın yerine kendin cevap ver**.
- **Gereksinim uyumu:** case'deki 31 madde → kod → kanıt (`webui/requirements.py`, `docs/08_GEREKSINIM_UYUMU.md`): 26 karşılandı, 3 kısmen, 2 organizatörden bekleniyor.
- Ajan düzeltmeleri: gün bazlı bilet (Day Pass), kapanıştaki son "evet", ret çift anahtarı, fiyat sorusunda teklife geçiş, teklif tavanı, sesli onayda doldurulmamış yer tutucu (eski hata), RuleBrain NameError (eski hata) + regresyon testleri.
- Simülatör: insan gibi konuşan personalar, teklifin gizli bütçeye uyup uymadığını bilme, uç noktalar iş parçacığında.
- Testler: 21 geçiyor · 1.000 persona: 865 sipariş, 0 ihlal.

### ✅ M3 — v1 sandbox adaptörü, OpenAI seçimi ve teslim denetimi (`9497af3`)
- Adaptör, saklanan organizatör sözleşmesindeki `/api/v1`, `tier_id`, quote, hold ve ses simülasyonu alanlarına uyarlandı.
- OpenAI, panelden veya `--brain openai` ile seçilebilir; anahtar kalıcı olarak yazılmaz.
- Panel ana ekranı demo, yerel kanıt ve teslim açıklarını ayıracak şekilde sadeleştirildi.
- Yerel smoke koşusu gerçek HTTP mock ile çalıştı. Kural ajanı bu koşuda 0/1 geçti; dil seçimi ve satış kapatma hâlâ iyileştirme gerektiriyor.

---

## Sıradaki adımlar
1. 12 personalık local koşuda p06/p07 ve Türkçe dil seçimi sorunlarını düzelt (`docs/07`, `docs/09`).
2. Organizatörden gerçek sandbox'ta sipariş için gereken `approval_id` kaynağını öğren; adaptöre bağla.
3. Temiz bir venv'de `pytest -q` çalıştır; bu ortamda Starlette `TestClient` bekliyor.
4. Ekip onayıyla, `ALLOW_EXTERNAL_SANDBOX=1` kullanarak küçük üç kanallı gerçek sandbox smoke testi yap.
5. Yeni API anahtarıyla küçük persona kümesinde OpenAI/Claude karşılaştırması çalıştır.

## Nasıl çalıştırılır
```bash
.venv/bin/python -m webui.app            # panel → http://127.0.0.1:8090
.venv/bin/python -m pytest -q
.venv/bin/python -m scripts.run_persona_tests --brain local
```
