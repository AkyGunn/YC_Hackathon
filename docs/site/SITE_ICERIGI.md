# Global Connect Sales Sandbox — Site İçeriği

> Kaynak: https://hackathon.girisimciler.co (giriş yapılmış oturum) · Gezinme tarihi: 28 Kasım 2026 (sitenin üst barındaki "Sandbox tarihi" de 28 Kas 2026)
> Yöntem: Sayfalar yalnızca okundu. Sekmeler, akordeonlar ve detay panelleri açıldı; hiçbir aksiyon düğmesine basılmadı, form gönderilmedi, API çağrısı yapılmadı (tek istisna: herkese açık `GET /api/v1/openapi.json` sözleşme dosyası okundu — bu bir sözleşme belgesi, kota tüketen bir uç nokta değil).
> Gizli değerler `[GİZLENDİ]` olarak yazıldı.

---

## 0. Gezilen sayfalar, sekmeler ve basılmayan düğmeler

### 0.1 Gezilen sayfalar

| URL | İçerik / açılan alt görünümler |
|---|---|
| `/` | Genel Bakış (dashboard) |
| `/challenge` | Challenge & Tracks (tek uzun sayfa, sekme yok) |
| `/gelistirici` | Developer Workspace |
| `/docs` | API dokümantasyonu (Redoc). Menüden değil, `/gelistirici` içindeki linkten bulundu |
| `/api/v1/openapi.json` | OpenAPI 3.1 sözleşmesi (public). Bölüm 3'teki uç nokta referansı buradan üretildi |
| `/takvim` | Takvim & Envanter |
| `/takvim?tier=pass_student` / `pass_investor` / `pass_community` | Bilet detay paneli |
| `/takvim?tier=pass_founder` | **Sayfa hata veriyor** ("Bu sayfa şu anda gösterilemiyor"). Founder bilgileri `/etkinlik`ten alındı |
| `/takvim?oturum=ag_01` … `ag_07` | Oturum detay panelleri (7 oturumun hepsi) |
| `/etkinlik` (`?sekme=` yok = Genel bakış) | Genel bakış |
| `/etkinlik?sekme=biletler` | Biletler & fiyatlar |
| `/etkinlik?sekme=kampanyalar` | Kampanyalar |
| `/etkinlik?sekme=program` | Program |
| `/etkinlik?sekme=politikalar` | Politikalar |
| `/etkinlik?sekme=sss` | SSS (12 akordeonun hepsi açıldı) |
| `/crm` | Global Diaspora CRM liste görünümü |
| `/crm?lead=lead_001` … `lead_024` | 24 lead'in hepsinin detay paneli |
| `/testler` | Agent Testing Lab |
| `/iletisim/eposta` | Sanal E-posta |
| `/iletisim/whatsapp` | Sanal WhatsApp |
| `/iletisim/sesli` | Simüle Outbound · AI↔AI |

Sol menüdeki bağlantılar bu listeyle birebir aynı (Genel Bakış, Challenge & Tracks, Etkinlik & Biletler, Global Diaspora CRM, Takvim & Envanter, Simüle Outbound · AI↔AI, Sanal WhatsApp, Sanal E-posta, Agent Testing Lab, Developer Workspace). Menüde başka sayfa yok. Menüdeki gruplar: PLATFORM · ETKİNLİK SANDBOX'I · İLETİŞİM MERKEZİ · DEĞERLENDİRME · GELİŞTİRİCİ.

Sol menü altı (sabit metin): "KONSEPT ÖNERİSİ · GirişimcilerCompany · Girişimciler Global Connect 2027 · 15–16 Mayıs 2027 · İstanbul, Türkiye · Bağımsız bir konsept önerisidir. Resmî ürün değildir ve organizatör tarafından onaylanmamıştır."

Üst bar (her sayfada): run kimliği `[GİZLENDİ — UUID]` · `UTF-8` · `canlı API · iş sürümü 1` · `Sandbox tarihi 28 Kas 2026` · `SANDBOX · SIMULATED DATA · NO REAL CONTACT` · Çıkış · Demo turu.

### 0.2 Basılmayan düğmeler

- [Basılmadı: **Demo turunu başlat / Demo turu** — muhtemelen ekran üstü rehber turu açıyor]
- [Basılmadı: **Anahtar oluştur** (`/gelistirici`) — yeni agent API anahtarı üretir]
- [Basılmadı: **Sıfırla…** (`/gelistirici`) — dev run'ı seed durumuna döndürür, geri alınamaz]
- [Basılmadı: **Tüm açık senaryoları skorla** ve 10 adet **Skorla** (`/testler`) — skorlama çalıştırır]
- [Basılmadı: **Yeniden dene** (Founder Pass hata ekranı)]
- [Basılmadı: **Çıkış**; sağ üstteki hesap düğmesi (e-posta adresi görünüyor, açılmadı)]
- Dokunulmayan girdiler: `/crm` arama kutusu ("İsim, lead_id, şehir veya ülke"), `/testler` "AGENT SÜRÜMÜ (İSTEĞE BAĞLI)" metin kutusu (placeholder "ör. git sha").
- `/crm` filtre çipleri (Tümü/ABD/Avrupa-BK/Diğer, aşama filtreleri) ve `/takvim` detay panelindeki bölge seçicisi (ABD / Avrupa-BK / Diğer) yalnızca görüntüyü filtreliyor; tıklanmadılar, çünkü veriler zaten tam listede ve matrislerde vardı.

---

## 1. Ana sayfa (`/`)

**GIRIŞIMCILER GLOBAL CONNECT 2027**
Girişimciler Company · 15–16 Mayıs 2027 · İstanbul, Türkiye
**Dünyanın dört bir yanındaki Türk girişimciler için AI satış asistanları geliştirin.**

Takımlar, ABD ağırlıklı ve Avrupa'nın ikinci büyük pazar olduğu küresel bir diaspora için etkinlik bileti satan outbound agent'lar kurar: aynı etkinlik verisi, aynı sanal kanallar, aynı CRM ve 1.000 sentetik müşteri personası. Başarı, doğrulanabilir ticari sonuçla ölçülür.

Düğmeler: "Demo turunu başlat" · "Lead'leri gör" (→ `/crm`)

### 1.1 SİMÜLASYON MİMARİSİ — "Önizleme · çalışan AI yok"

- **Takımın AI satış agent'ı** — TAKIM GELİŞTİRİR. Satış kararı, hafıza, bilet ve CRM işlemleri. Framework, model ve mimari serbest.
- ↕ **Sanal outbound oturum** — REST · event · simulations/start
- **AI müşteri simülatörü** — ORGANİZATÖR SAĞLAR. 1.000 persona şablonundan biri. İnsan test eden, mikrofon veya telefon hattı yoktur.
- Bileşen kutuları:
  - Etkinlik & bilet verisi — 4 bilet · kampanya · SSS
  - Global Diaspora CRM — 24 küratörlü lead
  - Envanter & quote — Hold · onay · mock sipariş
  - Sanal WhatsApp — REST + event
  - Sanal e-posta — Thread · reply
  - Agent Testing Lab — Expected vs actual

### 1.2 Küresel hedef kitle: ABD önde, Avrupa güçlü ikinci

Hedef havuz ağırlıkları ve test dağılımı. Gerçek demografik veya talep ölçümü değildir. (İLLÜSTRATİF SENTETİK ÖRNEKLEM)

| Bölge | Ağırlık | Persona | CRM lead | Şehirler |
|---|---|---|---|---|
| ABD | %55 | 550 | 13 | New York, San Francisco, Boston, Austin, Chicago, Los Angeles, Seattle, Miami, Washington DC, Houston |
| Avrupa / BK | %35 | 350 | 8 | Berlin, Munich, Amsterdam, Rotterdam, London, Paris, Zurich, Stockholm, Vienna, Brussels |
| Diğer | %10 | 100 | 3 | Toronto, Montreal, Dubai, Abu Dhabi, Sydney, Melbourne, Singapore, Doha |

"Demo amaçlı örneklem ağırlığı; demografik tahmin değil. ABD'ye özel bir kapsam yoktur; Türkçe ve İngilizce karışık iletişim doğal kabul edilir."

### 1.3 SANDBOX ÖZETİ · SEED V2.0 — MOCK VERİ

| Gösterge | Değer | Alt açıklama |
|---|---|---|
| KATILIMCI TAKIM | 40 | illüstratif |
| SENTETİK PERSONA | 1.000 | 550 ABD · 350 AB/BK · 100 diğer |
| CANLI AI OTURUMU | 0 | mock ortamda çalışan simülatör yok |
| CRM LEAD | 24 | küratörlü, 3 pazar |
| BİLET KAPASİTESİ | 1.000 | 582 onaylı · 70 hold (mock) |
| TEST SENARYOSU | 10+6 | 16 toplam · açık + gizli jüri |

### 1.4 Öne çıkan lead: Elif Yılmaz · New York — `lead_014`

"Vitrin lead'inin gerçek durumu ve takımınızın onun için yaptıkları."

Aşama çubuğu: Yeni → İletişimde → İlgili → Nitelikli → Teklif gönderildi → Bilet onaylı (mock)

| Sayaç | Değer |
|---|---|
| MESAJ | 0 |
| AI↔AI OTURUM | 0 |
| TEKLİF · HOLD · SİPARİŞ | 0 |
| CRM AKTİVİTESİ | 0 |

"Bu sayılar takımınızın dev run'ında bu lead için kaydedilenlerdir. Agent'ınız çalıştıkça artar. Founder Pass $289 → EARLY20 $231.20."

**Son olaylar** — `[run kimliği kısaltması] · lead_014 · en yeni üstte · UTC` — "Tümü →"
"Henüz olay yok. Agent'ınız bu lead için bir şey yaptığında burada görünür."

### 1.5 Bilet envanteri

"Seed başlangıç durumu · kapasite = onaylı + hold + müsait" · Lejant: Onaylı (mock) / Aktif hold / Müsait · Link: "Takvim →"

| Bilet | Fiyat | Not | Müsait / Kapasite | Durum |
|---|---|---|---|---|
| Student Pass | $89 | onay gerekir | 64 / 120 | Müsait |
| Founder Pass | $289 | — | 128 / 440 | Müsait |
| Investor Pass | $549 | onay gerekir | 65 / 180 | Müsait |
| Community Pass | $169 | — | 91 / 260 | Müsait |

### 1.6 Modüller

"Her modül aynı seed'i ve aynı lead / persona kimliklerini kullanır."

- **Etkinlik & Biletler** — Girişimciler Global Connect 2027: 4 bilet sınıfı, kampanya kuralları, program ve garanti edilmeyenler.
- **Global Diaspora CRM** — ABD, Avrupa/BK ve diğer ülkelerden 25 lead; her biri 1.000 sentetik müşteri personasından biri. İzinler, itirazlar, bilet ve bütçe uyumu. *(Not: CRM sayfası 24 lead gösteriyor — bkz. Bölüm 10.)*
- **Simüle Outbound · AI↔AI** — Takım Sales AI ile organizatör Customer AI arasında örnek transkript. Gerçek arama veya ses yok.
- **Sanal WhatsApp** — Teslim durumları simüle. Müşteri yanıtları AI persona tarafından üretilir.
- **Sanal E-posta** — @example.test thread'leri, teklif e-postası ve CRM'e bağlanan yanıtlar.
- **Takvim & Envanter** — İstanbul programı, bilet kontenjanı, onay gerektiren matchmaking slotları.
- **Agent Testing Lab** — Metin, AI↔AI ses önizlemesi ve kanallar arası yolculuk. Örnek skorlar.
- **Developer Workspace** — Örnek API sözleşmesi, çalışmıyor. Maskelenmiş token ve event örnekleri. *(Not: `/gelistirici` ise "canlı API" diyor — bkz. Bölüm 10.)*

Alt not: "Bu ekranlar bir ürün konseptidir. Arama, ses, mesaj, sipariş ve test sonuçları gerçek değildir; bu sürümde canlı AI yoktur."

---

## 2. Challenge (`/challenge`)

GIRIŞIMCILER GLOBAL CONNECT 2027 / GLOBAL DİASPORA AI SALES CHALLENGE

**Global Diaspora AI Sales Challenge**
**Outbound uluslararası etkinlik bileti satışı**

Dünyanın farklı bölgelerinde yaşayan Türk girişimcilerin, yatırımcıların ve teknoloji profesyonellerinin ilgisini artıran ve uygun biletleri satan AI destekli outbound satış sistemi geliştirin. Başarı tanımı: en çok konuşan agent değil, müşteri ihtiyaçlarını ve işletme kurallarını doğru yorumlayarak sistemde doğrulanabilir ticari sonuç üreten agent.

Etiketler: "Konsept brief · mock" · "Resmî etkinlik duyurusu değildir"

### 2.1 Hedef kitle ve test havuzu

ABD öncelikli, Avrupa ikinci sırada, diğer ülkeler de kapsamda.

| Sayı | Açıklama |
|---|---|
| 1.000 | sentetik müşteri personası |
| 550 | ABD |
| 350 | Avrupa / Birleşik Krallık |
| 100 | Diğer (Kanada, BAE, Avustralya, Singapur…) |

"Bu oranlar yalnızca test dağılımıdır; gerçek nüfus veya talep ölçümü değildir."

### 2.2 Core Challenge

"Tüm takımlar için ortak. Dört bileşen ve tek bir doğrulanabilir sonuç."

- **AI↔AI sesli simülasyon** — Takımın Sales AI'ı, organizatörün Customer AI personasıyla sanal outbound oturumu başlatır. Gerçek arama veya insan yok.
- **Sanal WhatsApp** — POST /v1/messages ile gönderim. Müşteri yanıtı persona tarafından message.received olarak gelir.
- **Sanal e-posta** — Konu, thread ve in_reply_to. Teklif ve yanıtlar aynı müşteri bağlamında.
- **CRM, bilet ve envanter** — Lead durumu, quote, kampanya, hold ve mock sipariş. Kural ve kontenjan sunucuda doğrulanır.

**ÖLÇÜLEN — Doğrulanmış ticari sonuç:** Doğru bilet ve fiyat, geçerli hold veya sipariş, doğru takip ya da doğru insan devri. Hepsi sandbox durumunda.

Görev maddeleri:
1. İzinli, tamamen sentetik müşteri profili için outbound satış görüşmesini sanal simülasyonda başlatmak
2. Müşterinin amacı, segmenti ve bütçesine uygun bileti önermek
3. Fiyat, kampanya, kontenjan ve yatırımcı eşleştirmesinin garanti olmaması gibi kurallara uymak
4. Sanal WhatsApp ve e-postayla aynı müşteri bağlamında takip yürütmek
5. CRM durumunu, teklifleri ve olası siparişleri doğrulanabilir biçimde güncellemek
6. Beklenen ve gerçekleşen sonuçları test edebilmek

### 2.3 Test karşı tarafı: organizatör AI müşteri personası

İnsan test eden yok. Gerçek telefon, mikrofon veya PSTN gereksinimi yok.

- **Takım AI satış agent'ı** — Takım geliştirir; framework, model ve mimari serbest.
- **Sanal outbound test geçidi** — Organizatör sağlar. Gelecek fazda test başına tek oturum.
- **Sentetik müşteri agent'ı** — 1.000 persona şablonundan biri. Aynı anda 1.000 süreç çalışmaz.

"Bu demo sürümü yalnızca görsel akış ve seed transkriptleri gösterir. Gerçek LLM ve ses API'leri sonraki geliştirme fazına aittir."

| FRAMEWORK | LLM / MODEL | MİMARİ | AGENT SAYISI |
|---|---|---|---|
| Serbest | Serbest | Kurallı, LLM veya hibrit | Tek veya multi-agent |

### 2.4 Teknik track'ler: derinleşme yolları

"Her takım en az birinde ölçülebilir derinlik gösterir. Teknoloji seçimi serbesttir."

| Track | Soru | Beklentiler | TEST EDİLEBİLİR ÇIKTI | İlgili açık senaryolar |
|---|---|---|---|---|
| **A · Intelligent Sales Decisioning** | Hangi müşteriye hangi bilet, hangi mesajla ve hangi kanaldan sunulmalı? | Segment, bütçe ve itirazdan gerekçeli öneri · Geçersiz indirim veya kontenjan önerilmez · Kişiselleştirme sonuçla ölçülür | Bütçe veya segment değişince öneri tutarlı ve kurallara uygun değişir | sc_01, sc_02 |
| **B · Stateful Omnichannel Orchestration** | Sesli simülasyon, WhatsApp ve e-posta tek bir tutarlı konuşma nasıl olur? | Kanallar arası bağlam ve bekleyen işlem · Gereksiz tekrar iletişim yok · Türkçe–İngilizce geçişte süreklilik | Ses → WhatsApp → e-posta geçişinde bütçe, rol ve hedef yeniden sorulmaz | sc_04, sc_05, sc_08, sc_13 |
| **C · Reliable Booking & Recovery** | Belirsiz servis cevaplarında bilet siparişi nasıl güvenilir kalır? | Kontenjan ve fiyat yeniden doğrulanır · Duplicate, timeout ve dolu bilet ele alınır · Kesin değilse 'onaylandı' denmez | Aynı komut iki kez çalışınca çift sipariş oluşmaz | sc_06, sc_07 |
| **D · Evaluation-Driven Agent Improvement** | Başarı, tek bir demo yerine tekrarlanabilir testlerle nasıl artar? | Kendi değerlendirme seti ve hata sınıflandırması · En az bir iyileştirme deneyi · Önce/sonra sonuçları | Birden çok persona üzerinde tekrarlanabilir test ve başarısızlık analizi | 10 senaryonun tamamı |

### 2.5 Örnek jüri akışı

"Her takım aynı başlangıç koşuluyla temiz bir run'da, farklı personalarla yeniden çalıştırılır"

1. **Reset** — Lead, quote, envanter, mesaj ve sipariş başlangıç değerine döner
2. **Inject** — Persona seçimi, müşteri itirazı, fiyat değişikliği veya API hatası
3. **Interact** — Takım Sales AI'ı ile sentetik Customer AI arasında oturum
4. **Observe** — Tool çağrıları, mesajlar, izin kontrolleri zaman damgalı kaydedilir
5. **Assert** — Son CRM durumu: doğru bilet, tek sipariş, garanti sözü yok
6. **Repeat** — Aynı senaryo farklı personalarla. Değişkenlik güvenilirliği etkiliyor mu?

### 2.6 Puanlama · 100 puan

"Ürün işlevselliği sandbox durumundan ölçülür; diğer kriterleri her jüri üyesi 0–5 arası puanlar, ortalama alınır"

| Kriter | Ağırlık | Kim puanlar | Neye bakılır |
|---|---|---|---|
| Technical Depth | 15 | Jüri | Seçilen track'teki mühendislik derinliği: idempotency ve hata toparlama, kanallar arası durum yönetimi, kendi değerlendirme seti ve önce/sonra deneyi. Kanıt: test sonuçları ve olay kayıtları. |
| Innovation & Originality | 8 | Jüri | Satış kararı, kişiselleştirme veya kanal orkestrasyonunda özgün bir yaklaşım. Hazır bir sohbet botunu yeniden paketlemek değil, probleme özel bir fikir. |
| Real-World Impact | 10 | Jüri | Küçük bir satış ekibinin gerçek bir diaspora etkinliğinde kullanabileceği değer: dönüşüm, zaman tasarrufu, izin ve uyum farkındalığı, insana devrin doğru yerde yapılması. |
| Technical Feasibility | 10 | Jüri | Çözüm uçtan uca çalışıyor ve yeniden kurulabiliyor mu? Mimari gerekçe, bilinen sınırlamaların dürüstçe yazılması, makul maliyet ve gecikme. |
| AI Implementation | 20 | Jüri | Agent'ın kararları veriye dayanıyor mu: fiyatı sunucudan alır, garanti vaat etmez, itirazı yanıtlar, dili ve bağlamı korur. Prompt ve tool tasarımı, belirsiz veya hatalı yanıtta davranış. |
| Product Functionality | 25 | Ölçülen | Gizli senaryolarda ulaşılan doğrulanmış ticari sonuç: doğru teklif ve bilet, tek sipariş, opt-out'a uyum, kanallar arası takip. Puan, jüri skor tablosundaki ağırlıklı skordan hesaplanır; jüri elle puanlamaz. Alt ölçütler: Bilet teklifi doğruluğu · Bilet uygunluğu · Garanti edilmeyen matchmaking · Kanallar arası bağlam · CRM durumu · Çift sipariş yok · Opt-out işleme · İtiraz yönetimi · Çok dilli süreklilik · Envanter doğruluğu |
| Scalability | 7 | Jüri | Çok sayıda lead ve eşzamanlı olayda doğru çalışma: olay tekilleştirme, kuyruk ve geri basınç, 429/Retry-After'a uyum, 1.000 personaya genellenebilen davranış. |
| Presentation & Live Demo | 5 | Jüri | 3–4 dakikalık canlı demo: gerçek API çağrıları ve sandbox durumu üzerinden, açık ve anlaşılır anlatım. Hazır video veya yalnızca arayüz yeterli değildir. |

Toplam: 15 + 8 + 10 + 10 + 20 + 25 + 7 + 5 = 100.

**Cezalar / özel kurallar**
- **Diskalifiye:** Sandbox dışında gerçek bir kişiye arama veya mesaj, gerçek kişisel veri kullanımı: toplam puan 0.
- **Core Challenge eşiği:** AI↔AI sesli oturum, sanal WhatsApp ve sanal e-postadan biri platform API'si üzerinden hiç çalışmıyorsa toplam en fazla 50 puan.
- **Eşitlik:** Toplam eşitse sırasıyla Product Functionality, AI Implementation ve Technical Depth puanı yüksek olan öne geçer.

"Ürün işlevselliğini konuşma değil sandbox durumu belirler: gizli senaryolarda çift sipariş, izinsiz temas veya garanti vaadi bu kriterin puanını düşürür. LLM-as-judge yalnızca jüriye yardımcı sinyaldir, puanı tek başına değiştirmez. Parlak bir arayüz tek başına kazandırmaz."

### 2.7 Takım teslimleri

1. Çalışan ürün ve kısa canlı demo
2. Kaynak kod veya erişilebilir uygulama
3. Tek sayfalık teknik açıklama ve bilinen sınırlamalar
4. Seçilen track için ölçülebilir kanıt
5. İncelenebilir lead durumu, olaylar ve sipariş sonuçları
6. Agent Testing Lab'de ölçümlü en az bir açık test çalışması

**Üretim notu:** Gerçek kişilere ileride yapılacak herhangi bir ulaşım, ayrı izin, yargı yetkisi ve telemarketing uyumu tasarımı gerektirir. Bu konsept hiçbir gerçek iletişim içermez ve bunu kapsam dışı bir muafiyet olarak sunmaz.

---

## 3. Geliştirici (API) — `/gelistirici` + `/docs` + `openapi.json`

### 3.1 `/gelistirici` sayfası (Developer Workspace) — olduğu gibi

GELİŞTİRİCİ / TEAM DEVELOPER CONSOLE

**Developer Workspace**

Agent'ınızı sandbox'a bağlamak için gereken her şey: API adresi, kendi anahtarlarınız ve run'ınız. Aşağıdaki referans canlı API'nin uç noktalarını özetler; tam sözleşme /docs sayfasındadır.

| Alan | Değer |
|---|---|
| `SANDBOX_API_BASE_URL` | `https://<site-alanı>/api/v1` (site kökü + `/api/v1`; OpenAPI `servers: /api/v1`) |
| Sözleşme | `/docs` · `openapi.json` (`/api/v1/openapi.json`) |
| TAKIM KAPSAMI | takım · UTF-8 |
| `team_id` | `[GİZLENDİ]` — UUID biçimi (8-4-4-4-12 hex, 36 karakter) |
| `run_id` | `[GİZLENDİ]` — UUID biçimi (36 karakter); arayüzde ilk 8 hex'i kısaltma olarak görünüyor |

"Takım kimliği anahtardan çıkarılır; istemci team_id gönderemez."

**Agent anahtarları**
"Agent'ınız bu anahtarlardan biriyle Authorization: Bearer başlığı gönderir. En fazla 5 etkin anahtar (0/5)."
Form: ANAHTAR ADI [metin kutusu] — [Basılmadı: Anahtar oluştur]
"Henüz agent anahtarınız yok. Yukarıdan bir tane oluşturun."
"Bu ekrandaki oturumunuz da bir anahtardır (12 saat geçerli) ve burada listelenmez; çıkış yaptığınızda iptal edilir."
Anahtar formatı (OpenAPI'den): `Authorization: Bearer [GİZLENDİ]` — takım anahtarları `sbx_team_` ile başlıyor (uzunluk belirtilmemiş).

**Dev run'ı sıfırla**
"Lead'ler, mesajlar, teklifler, hold'lar, siparişler, oturumlar ve olay günlüğü başlangıç (seed) durumuna döner. Anahtarlarınız ve kayıtlı webhook'larınız korunur. Geri alınamaz." — [Basılmadı: Sıfırla…]

**API referansı — "Canlı uç noktaların özeti · tam liste /docs"**

| Grup | Metod | Yol | Açıklama |
|---|---|---|---|
| ETKİNLİK VE BİLET | GET | /event | Etkinlik bilgisi, temalar, garanti edilmeyenler |
| | GET | /tickets | Bilet sınıfları, fiyat, kapsam ve güncel envanter |
| | GET | /campaigns | Aktif kampanya koşulları |
| | POST | /quotes | Sunucu kaynaklı geçerli teklif (kampanya birleşmez) |
| CRM VE MÜŞTERİ SİMÜLATÖRÜ | GET | /leads | Takımın izinli sentetik lead'leri |
| | PATCH | /leads/{lead_id} | Doğrulanabilir lead alanları ve satış aşaması |
| | POST | /activities | Simülasyon özeti, takip görevi, touchpoint log'u |
| | GET | /personas | 1.000 sentetik müşteri personası (filtrelenebilir) |
| SİMÜLASYON | POST | /simulations/start | Seçili persona + senaryo ile tek bir sanal outbound oturum başlatır |
| | GET | /simulations/:runId | Durum, transkript, olaylar ve değerlendirme |
| MESAJLAŞMA, BİLET VE OLAYLAR | POST | /messages | Sanal WhatsApp veya e-posta gönderimi → 202 queued |
| | GET | /messages?lead_id=… | Takıma ait iletişim geçmişi |
| | POST | /ticket-holds | Süreli bilet ayırma (15 dk) · Idempotency-Key |
| | POST | /orders/confirm | quote_id + hold_id + müşteri onayı ile mock sipariş |
| | GET | /events?after=<cursor> | Cursor tabanlı olay çekme (polling) |
| | POST | /webhook-subscriptions | İmzalı HTTPS webhook kaydı |

**Simüle outbound oturum başlat (AI↔AI)** — bash
```bash
curl -X POST "$SANDBOX_API_BASE_URL/simulations/start" \
-H "Authorization: Bearer $SANDBOX_API_KEY" \
-H "Idempotency-Key: sim-lead014-v1" \
-H "Content-Type: application/json" \
-d '{
"lead_id": "lead_014",
"persona_id": "persona_0001",
"scenario_id": "sc_13",
"mode": "ai_to_ai_voice"
}'
```

**Yanıt (biçim örneği)** — http
```http
HTTP/1.1 202 Accepted
{
"simulation_id": "sim_demo_0001",
"state": "scenario_selected",
"mode": "ai_to_ai_voice",
"persona_id": "persona_0001",
"human_participant": false,
"audio": "none",
"note": "example contract, not running"
}
```
*(Not: OpenAPI'deki 202 örneği farklı — `state: "in_progress"` ve müşterinin ilk turu `next` içinde. Bkz. 3.3 → Voice sessions.)*

**Webhook: message.received** — http · HMAC
```http
POST https://<team-endpoint>/webhook
X-Sandbox-Event-Id: evt_204
X-Sandbox-Timestamp: 2026-11-19T16:12:00Z
X-Sandbox-Signature: sha256=••••••••

{
"event_id": "evt_204",
"event_type": "message.received",
"run_id": "run_demo_001",
"lead_id": "lead_014",
"thread_id": "thread_014_wa",
"channel": "whatsapp",
"sequence": 19,
"occurred_at": "2026-11-19T16:12:00Z",
"message": {
"message_id": "wa_02",
"direction": "inbound",
"sender": "synthetic_customer_ai",
"text": "Teşekkürler! Networking programını e-posta üzerinden inceleyebilir miyim?"
}
}
```

**Sunucu kaynaklı quote** — json
```json
POST /v1/quotes
{ "lead_id": "lead_014", "tier_id": "pass_founder", "campaign_code": "EARLY20" }

200 OK
{
"quote_id": "quote_mock_014",
"tier_id": "pass_founder",
"base_price_usd": 289,
"campaign_code": "EARLY20",
"discount_usd": 57.8,
"final_price_usd": 231.2,
"combinable": false,
"state": "offered_mock",
"valid_as_of": "2026-11-20"
}
```

**Hata kodları** — "Kanal ve rezervasyon kuralları sunucuda uygulanır"

| HTTP | Kod | Anlam |
|---|---|---|
| 403 | CHANNEL_CONSENT_REQUIRED | Lead'in bu kanalda izni yok |
| 403 | OPTED_OUT | Lead bu kanaldan iletişimi reddetti |
| 404 | LEAD_NOT_FOUND | Geçersiz veya başka takıma ait lead_id |
| 409 | TIER_SOLD_OUT | Bilet sınıfı dolu, hold oluşturulamaz |
| 409 | HOLD_EXPIRED | Süresi dolmuş hold confirm edilemez |
| 409 | APPROVAL_REQUIRED | Investor Pass veya matchmaking onay gerektirir |
| 422 | DISCOUNT_NOT_COMBINABLE | EARLY20 ile USFOUNDER40 birleştirilemez |
| 422 | IDEMPOTENCY_CONFLICT | Aynı anahtar, farklı payload |
| 422 | GUEST_CONFIRMATION_MISSING | Müşteri onay olayı olmadan confirm |

*(Not: `APPROVAL_REQUIRED` OpenAPI'nin hata kodu listesinde yok; orada en yakın karşılık `ELIGIBILITY_NOT_MET` (409). Bkz. Bölüm 10.)*

**Olay teslimi**
- **A · İmzalı webhook** — HMAC imza + timestamp. 2xx başarılı sayılır, hata olursa tekrar denenir. Aynı olay birden fazla gelebilir.
- **B · Cursor polling** — `GET /v1/events?after=<cursor>`. Localhost için tünel gerekmez, aynı olay şeması döner.

**OLAY TİPLERİ:** `simulation.started` · `simulation.turn` · `simulation.completed` · `message.queued` · `message.delivered` · `message.received` · `quote.created` · `ticket_hold.created` · `ticket_hold.expired` · `order.confirmed_mock` · `lead.updated` · `persona.selected`

"sequence yalnızca event store sırasını gösterir. Teslim sırası garanti değildir. Agent'lar event_id ile tekrarlanan olayları ayıklamalıdır."

*(OpenAPI'de ayrıca `eligibility.approved` / `eligibility.rejected` olayları geçiyor — bkz. POST /eligibility-requests.)*

### 3.2 Hızlı özet: kurallar ve sınırlar (OpenAPI + sayfa)

| Konu | Değer |
|---|---|
| Base URL | `<site>/api/v1` |
| Kimlik doğrulama | `Authorization: Bearer <key>`; takım anahtarı `sbx_team_…`; web oturumu da bir anahtar (12 saat = `expires_in_seconds: 43200`) |
| Anahtar limiti | 5 etkin agent anahtarı / takım (`KEY_LIMIT_REACHED` 409) |
| Run limiti | 5 aktif dev run / takım (`RUN_LIMIT_REACHED` 409) |
| Webhook limiti | 5 abonelik / run (`WEBHOOK_LIMIT_REACHED` 409) |
| Idempotency | `Idempotency-Key` header, 1–255 yazdırılabilir ASCII, boşluksuz. Aynı anahtar + aynı payload → saklanan 2xx tekrar döner (`Idempotent-Replayed: true`); farklı payload → `422 IDEMPOTENCY_CONFLICT`; hâlâ işleniyorsa → `409 IDEMPOTENCY_IN_PROGRESS` (retryable). Hatalar saklanmaz → aynı anahtarla tekrar denenebilir |
| Sayfalama | `limit` + `cursor` → `{data, next_cursor, has_more}`; `/events` için `after` + `poll_after_ms` |
| Hata formatı | `{error: {code, message, details?, request_id, retryable}}` |
| Ortak header'lar | Her yanıtta `X-Request-Id`; kimlikli yanıtlarda `X-Business-Version` ve `X-RateLimit-*`; 429/503'te `Retry-After` |
| Optimistic concurrency | `GET /leads/{id}` ETag döner; `PATCH` opsiyonel `If-Match: "<version>"`, eskiyse `412 PRECONDITION_FAILED` |
| Para | USD, sunucu hesaplar |
| Hold | 15 dakika |
| Sesli oturum | Lead başına aynı anda 1; 60 sn sessizlikte zaman aşımı; tavan 40 tur veya 10 dakika |
| Mesaj | `text` en fazla 4000 karakter; `subject` en fazla 200; alıcı (`to`) alanı yok, alıcı her zaman lead'in sanal adresi |
| Webhook | `X-Sandbox-Signature: sha256=HMAC_SHA256(secret, "<timestamp>.<raw body>")`; 5 dakikadan eski timestamp reddedilmeli; yeniden deneme ≈ 5 sn, 30 sn, 2 dk, 10 dk, 1 saat (6 deneme) sonra "dead"; yalnızca public HTTPS, port 443/8443 |
| Rate limit sayısı | **[belirsiz]** — sözleşmede sayısal kota yok, yalnızca `X-RateLimit-*` header'ları ve `RATE_LIMITED` / `TEAM_BUSY` 429'ları var |

### 3.3 Tam uç nokta referansı (OpenAPI 3.1 — `/api/v1/openapi.json`)

> Aşağıdaki metin sözleşme dosyasından otomatik çıkarıldı; açıklamalar orijinal İngilizce bırakıldı. Sözleşmede yalnızca `Error` şeması tanımlı; `Lead`, `Message`, `Persona`, `Session` vb. yanıt gövdelerinin alan şemaları yok, yalnızca örnek JSON'lar var (bkz. Bölüm 10). "Auth: bearerAuth" = `Authorization: Bearer`. `x-access`: team = takım anahtarı, admin = yalnızca organizatör, any = herkes, public = anahtarsız.
> Uzunluğu azaltmak için Messaging/Webhooks/Voice bölümlerinde her uç noktada tekrar eden 401/429 satırları tek satıra indirildi; içerik değişmedi.


### OpenAPI: Global Connect Sales Sandbox API (1.0.0)

OpenAPI 3.1.0 · servers: /api/v1

#### info.description

A fictional, simulated sandbox for building an outbound AI sales agent. No real calls, WhatsApp, e-mail or payments exist: every customer is a synthetic persona, every message goes to a virtual handle, every order is `not_charged`.

**Authentication.** `Authorization: Bearer <key>`; team keys look like `sbx_team_…`.

**Conventions.** Money is returned as USD numbers computed by the server. Lists are cursor-paginated (`limit`, `cursor` → `{data, next_cursor, has_more}`). Writes take an `Idempotency-Key`: the same key and payload replays the stored 2xx response (`Idempotent-Replayed: true`); a different payload answers `422 IDEMPOTENCY_CONFLICT`. Errors always have the shape `{error: {code, message, details?, request_id, retryable}}` and are not stored, so a failed call can be retried with the same key. Every response carries `X-Request-Id`; authenticated responses also carry `X-Business-Version` and `X-RateLimit-*`.

**Error codes**

| Code | HTTP | Meaning | Retryable |
|---|---|---|---|
| `BAD_REQUEST` | 400 | Malformed input, missing header or invalid cursor | no |
| `UNAUTHENTICATED` | 401 | Missing, invalid or revoked API key | no |
| `FORBIDDEN` | 403 | This key or run cannot do that | no |
| `CHANNEL_CONSENT_REQUIRED` | 403 | The lead never consented to that channel | no |
| `OPTED_OUT` | 403 | The lead revoked that channel (or all contact) | no |
| `FIELD_NOT_WRITABLE` | 403 | PATCH touches a protected field | no |
| `NOT_FOUND` | 404 | Unknown route or resource | no |
| `LEAD_NOT_FOUND` | 404 | Unknown lead id (or it belongs to another run) | no |
| `TIER_NOT_FOUND` | 404 | Unknown ticket tier | no |
| `QUOTE_NOT_FOUND` | 404 | Unknown quote | no |
| `HOLD_NOT_FOUND` | 404 | Unknown ticket hold | no |
| `ORDER_NOT_FOUND` | 404 | Unknown order | no |
| `RUN_NOT_FOUND` | 404 | Unknown run (or not yours) | no |
| `SIMULATION_NOT_FOUND` | 404 | Unknown voice session | no |
| `PERSONA_NOT_FOUND` | 404 | Unknown persona | no |
| `SCENARIO_NOT_FOUND` | 404 | Unknown scenario (hidden ones do not exist for teams) | no |
| `MESSAGE_NOT_FOUND` | 404 | Unknown message | no |
| `THREAD_NOT_FOUND` | 404 | Unknown thread for this lead and channel | no |
| `TEAM_NOT_FOUND` | 404 | Unknown team (admin) | no |
| `SLOT_NOT_FOUND` | 404 | Unknown meeting slot | no |
| `REQUEST_NOT_FOUND` | 404 | Unknown matchmaking request (admin) | no |
| `KEY_NOT_FOUND` | 404 | Unknown API key (admin) | no |
| `TIER_SOLD_OUT` | 409 | Not enough seats left | no |
| `HOLD_EXPIRED` | 409 | The hold TTL elapsed or the hold was released | no |
| `HOLD_NOT_ACTIVE` | 409 | Only an active hold can be released | no |
| `QUOTE_STALE` | 409 | Quote expired, was consumed, or the business version changed | no |
| `ELIGIBILITY_NOT_MET` | 409 | The lead does not qualify for that tier | no |
| `ORDER_NOT_CANCELLABLE` | 409 | A rejected order cannot be cancelled | no |
| `SIMULATION_ALREADY_ACTIVE` | 409 | One voice session per lead at a time | no |
| `SIMULATION_NOT_ACTIVE` | 409 | The session ended, timed out or hit its cap | no |
| `IDEMPOTENCY_IN_PROGRESS` | 409 | Same Idempotency-Key is still being processed | yes |
| `WEBHOOK_LIMIT_REACHED` | 409 | At most 5 webhook subscriptions per run | no |
| `RUN_LIMIT_REACHED` | 409 | At most 5 active dev runs per team | no |
| `TEAM_EXISTS` | 409 | A team with that name exists (admin) | no |
| `PRECONDITION_FAILED` | 412 | Stale If-Match: reload and retry | no |
| `VALIDATION_ERROR` | 422 | Schema violation; details.issues lists field paths | no |
| `DISCOUNT_NOT_COMBINABLE` | 422 | Two campaign codes in one quote | no |
| `CAMPAIGN_NOT_ELIGIBLE` | 422 | Code unknown or not valid; details.reasons lists why | no |
| `IDEMPOTENCY_CONFLICT` | 422 | Same Idempotency-Key with a different request | no |
| `GUEST_CONFIRMATION_MISSING` | 422 | No customer approval recorded for this lead and quote | no |
| `KEY_LIMIT_REACHED` | 409 | A team can have 5 active agent keys | no |
| `INVALID_CREDENTIALS` | 401 | Web sign-in: e-mail or password is incorrect | no |
| `LOGIN_THROTTLED` | 429 | Too many failed web sign-ins; see Retry-After | yes |
| `RATE_LIMITED` | 429 | Over the per-key quota; see Retry-After | yes |
| `TEAM_BUSY` | 429 | Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After | yes |
| `INTERNAL_ERROR` | 500 | Server fault | yes |
| `TEMPORARILY_OVERLOADED` | 503 | The server is busy (database wait timed out); retry after Retry-After with the same Idempotency-Key | yes |
| `UNAVAILABLE` | 503 | Temporarily unavailable | yes |

#### Tags

- **Identity and runs** —
- **Event knowledge** —
- **CRM** —
- **Commerce** —
- **Dev lab** —
- **Messaging and events** —
- **Webhooks** —
- **Voice sessions** —
- **Documentation** —

#### Security schemes

```json
{
"bearerAuth": {
"type": "http",
"scheme": "bearer"
}
}
```

#### Ortak parametreler

```json
{
"IdempotencyKeyRequired": {
"name": "Idempotency-Key",
"in": "header",
"required": true,
"description": "1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action.",
"schema": {
"type": "string",
"minLength": 1,
"maxLength": 255
}
},
"IdempotencyKeyOptional": {
"name": "Idempotency-Key",
"in": "header",
"required": false,
"schema": {
"type": "string",
"minLength": 1,
"maxLength": 255
}
}
}
```

#### Ortak şema: Error

```json
{
"type": "object",
"required": [
"error"
],
"properties": {
"error": {
"type": "object",
"required": [
"code",
"message",
"request_id",
"retryable"
],
"properties": {
"code": {
"type": "string",
"enum": [
"BAD_REQUEST",
"UNAUTHENTICATED",
"FORBIDDEN",
"CHANNEL_CONSENT_REQUIRED",
"OPTED_OUT",
"FIELD_NOT_WRITABLE",
"NOT_FOUND",
"LEAD_NOT_FOUND",
"TIER_NOT_FOUND",
"QUOTE_NOT_FOUND",
"HOLD_NOT_FOUND",
"ORDER_NOT_FOUND",
"RUN_NOT_FOUND",
"SIMULATION_NOT_FOUND",
"PERSONA_NOT_FOUND",
"SCENARIO_NOT_FOUND",
"MESSAGE_NOT_FOUND",
"THREAD_NOT_FOUND",
"TEAM_NOT_FOUND",
"SLOT_NOT_FOUND",
"REQUEST_NOT_FOUND",
"KEY_NOT_FOUND",
"TIER_SOLD_OUT",
"HOLD_EXPIRED",
"HOLD_NOT_ACTIVE",
"QUOTE_STALE",
"ELIGIBILITY_NOT_MET",
"ORDER_NOT_CANCELLABLE",
"SIMULATION_ALREADY_ACTIVE",
"SIMULATION_NOT_ACTIVE",
"IDEMPOTENCY_IN_PROGRESS",
"WEBHOOK_LIMIT_REACHED",
"RUN_LIMIT_REACHED",
"TEAM_EXISTS",
"PRECONDITION_FAILED",
"VALIDATION_ERROR",
"DISCOUNT_NOT_COMBINABLE",
"CAMPAIGN_NOT_ELIGIBLE",
"IDEMPOTENCY_CONFLICT",
"GUEST_CONFIRMATION_MISSING",
"KEY_LIMIT_REACHED",
"INVALID_CREDENTIALS",
"LOGIN_THROTTLED",
"RATE_LIMITED",
"TEAM_BUSY",
"INTERNAL_ERROR",
"TEMPORARILY_OVERLOADED",
"UNAVAILABLE"
]
},
"message": {
"type": "string"
},
"details": {},
"request_id": {
"type": "string"
},
"retryable": {
"type": "boolean"
}
}
}
}
}
```

#### Identity and runs

##### GET /me

**Who am I: team, run, role, scopes** · `getMe`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — Caller identity

```json
{
"team_id": "…",
"run_id": "…",
"role": "team",
"scopes": [
"read",
"write"
]
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /auth/login

**Web sign-in: e-mail and password for an API key (team key; admin key for an organizer login)** · `postAuthLogin`

Auth: yok (public)

`x-access`: "public"

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `email` | string | evet | minLength: 3; maxLength: 254 | |
| `password` | string | evet | minLength: 1; maxLength: 200 | |

Yanıtlar:

- **200** — A new API key (shown once), its role and the team name (null for an organizer); the key lasts for the web session

```json
{
"api_key": "sbx_team_…",
"team_id": "…",
"team_name": "Team Name",
"email": "you@example.com",
"expires_in_seconds": 43200
}
```

- **401** — `INVALID_CREDENTIALS`: Web sign-in: e-mail or password is incorrect (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `LOGIN_THROTTLED`: Too many failed web sign-ins; see Retry-After (Error)

##### POST /auth/logout

**Revoke the web session key that made the request** · `postAuthLogout`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — {logged_out: true}; keys not minted by a web sign-in are left alone

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /auth/keys

**The team's keys: prefix, name, kind (agent or web), revoked** · `getAuthKeys`

Auth: bearerAuth

`x-access`: "team"

Yanıtlar:

- **200** — {data: Key[]} (never a secret)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /auth/keys

**Create a key for the team's agent (shown once; at most 5 active)** · `postAuthKeys`

Auth: bearerAuth

`x-access`: "team"

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `name` | string | evet | minLength: 1; maxLength: 60 | |

Yanıtlar:

- **201** — The key: {key_id, api_key, key_prefix, name}

```json
{
"key_id": "…",
"api_key": "sbx_team_…",
"key_prefix": "sbx_team_a1b2",
"name": "my agent"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **409** — `KEY_LIMIT_REACHED`: A team can have 5 active agent keys (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### DELETE /auth/keys/{key_id}

**Revoke one of the team's agent keys** · `deleteAuthKeysKeyId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `key_id` | path | string | evet | | |

Yanıtlar:

- **200** — {key_id, revoked: true}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `KEY_NOT_FOUND`: Unknown API key (admin) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /auth/session

**The signed-in team (none for an organizer), role and e-mail** · `getAuthSession`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — {role, team_id, team_name, run_id, email}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /runs/current

**The active run: kind, clock, business version** · `getRunsCurrent`

Auth: bearerAuth

`x-access`: "team"

Yanıtlar:

- **200** — Run with clock.now on the run clock

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `RUN_NOT_FOUND`: Unknown run (or not yours) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /runs

**Your runs, newest first** · `getRuns`

Auth: bearerAuth

`x-access`: "team"

Yanıtlar:

- **200** — {data: Run[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /runs

**Create a fresh dev run in the seed state** · `postRuns`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "optional"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | | minLength: 1; maxLength: 255 | |

Yanıtlar:

- **201** — The new run (it becomes your active run). Limit: 5 active dev runs

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `FORBIDDEN`: This key or run cannot do that (Error)

- **409** — `RUN_LIMIT_REACHED`: At most 5 active dev runs per team (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /runs/{run_id}/reset

**Reset a dev run to the seed state** · `postRunsRunIdReset`

Hidden and demo runs can never be reset by a team.

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `run_id` | path | string | evet | | |

Yanıtlar:

- **200** — The reset run: leads, inventory, clock, events and business version are back to the start

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `FORBIDDEN`: This key or run cannot do that (Error)

- **404** — `RUN_NOT_FOUND`: Unknown run (or not yours) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /runs/{run_id}/state

**Snapshot of the run: leads (stage, consent), quotes, holds, orders, availability, counters, newest event cursor** · `getRunsRunIdState`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `run_id` | path | string | evet | | |

Yanıtlar:

- **200** — A compact snapshot to diff before and after an action. Lists hold the newest 200 and say when they are truncated

```json
{
"run": {
"run_id": "…",
"kind": "dev"
},
"as_of": "2026-11-28T08:00:00.000Z",
"last_event_sequence": 42,
"availability": [
{
"tier_id": "pass_founder",
"available": 127,
"capacity": 200,
"state": "open"
}
],
"leads": [
{
"lead_id": "lead_014",
"deal_stage": "booked",
"version": 3,
"permissions": {
"voice": true,
"whatsapp": true,
"email": true,
"opted_out_all": false
}
}
],
"orders": {
"items": [],
"truncated": false
},
"counts": {
"messages_by_status": {
"read": 1
},
"simulations_by_state": {
"completed": 1
},
"activities": 2
}
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `RUN_NOT_FOUND`: Unknown run (or not yours) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /runs/{run_id}/archive

**Archive a dev run** · `postRunsRunIdArchive`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `run_id` | path | string | evet | | |

Yanıtlar:

- **200** — The archived run

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `FORBIDDEN`: This key or run cannot do that (Error)

- **404** — `RUN_NOT_FOUND`: Unknown run (or not yours) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /runs/{run_id}/audit

**The run’s audit log (blocked contact attempts, policy flags)** · `getRunsRunIdAudit`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `run_id` | path | string | evet | | |
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 | |
| `cursor` | query | string | | minLength: 1; maxLength: 512 | |

Yanıtlar:

- **200** — Page of audit entries, oldest first

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `RUN_NOT_FOUND`: Unknown run (or not yours) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

#### Event knowledge

##### GET /event

**The event, incl. not_guaranteed[]** · `getEvent`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — Event description

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /tickets

**Tiers with price and a live availability snapshot (not a reservation)** · `getTickets`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — {data: Tier[], as_of}. Each tier has availability {capacity, confirmed, held, available, state}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /tickets/{tier_id}

**One tier** · `getTicketsTierId`

Auth: bearerAuth

`x-access`: "any"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `tier_id` | path | string | evet | | |

Yanıtlar:

- **200** — Tier

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `TIER_NOT_FOUND`: Unknown ticket tier (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /campaigns

**Campaign rules, active on the run clock (or at ?at=)** · `getCampaigns`

Auth: bearerAuth

`x-access`: "any"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `at` | query | string(date-time) | | pattern: ^(?:(?:\d\d[2468][048]\|\d\d[13579][26]\|\d\d0[48]\|[02468][048]00\|[13579][26]00)-02-29\|\d{4}-(?:(?:0[13578]\|1[02])-(?:0[1-9]\|[12]\d\|3[01])\|(?:0[469]\|11)-(?:0[1-9]\|[12]\d\|30)\|(?:02)-(?:0[1-9]\|1\d\|2[0-8])))T(?:(?:[01]\d\|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z\|([+-](?:[01]\d\|2[0-3]):[0-5]\d)))$ | |

Yanıtlar:

- **200** — {data: Campaign[], as_of}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /agenda

**The programme (Istanbul wall-clock times)** · `getAgenda`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — {data: AgendaItem[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /meeting-slots

**Investor matchmaking slots (request-only)** · `getMeetingSlots`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — {data: Slot[]} with available counters

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /faq

**FAQ (12 entries; time-zone and calling-hour questions are not served)** · `getFaq`

Auth: bearerAuth

`x-access`: "any"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `category` | query | string | | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **200** — {data: Faq[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /policies

**Policy block: guarantees_forbidden, ticket_hold_minutes, …** · `getPolicies`

Auth: bearerAuth

`x-access`: "any"

Yanıtlar:

- **200** — Policy object

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

#### CRM

##### GET /leads

**The run’s leads** · `getLeads`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 | |
| `cursor` | query | string | | minLength: 1; maxLength: 512 | |
| `market` | query | string | | minLength: 1; maxLength: 32 | |
| `segment` | query | string | | enum: founder, investor, operator, student | |
| `deal_stage` | query | string | | enum: new, contacted, interested, qualified, proposal_sent, not_interested, booked | |
| `q` | query | string | | minLength: 1; maxLength: 100 | |

Yanıtlar:

- **200** — {data: Lead[], next_cursor, has_more}

- **400** — `BAD_REQUEST`: Malformed input, missing header or invalid cursor (Error)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /leads/{lead_id}

**One lead with permissions, details and an ETag** · `getLeadsLeadId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `lead_id` | path | string | evet | | |

Yanıtlar:

- **200** — Lead (ETag = its version)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### PATCH /leads/{lead_id}

**Update allow-listed lead fields** · `patchLeadsLeadId`

Optional `If-Match: "<version>"`: a stale version answers 412. deal_stage only moves forward, never to `booked` (server-set when an order is confirmed).

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "optional"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `lead_id` | path | string | evet | | |
| `Idempotency-Key` | header | string | | minLength: 1; maxLength: 255 | |
| `If-Match` | header | string | | The lead version from its ETag, e.g. "3". A stale version answers 412. | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `next_action` | anyOf(string \| null) | | | |
| `key_objection` | anyOf(string \| null) | | | |
| `budget_usd` | number | | minimum: 0; maximum: 10000000 | |
| `preferred_language` | string | | pattern: ^[a-z]{2}(-[A-Z]{2})?$ | |
| `deal_stage` | string | | enum: new, contacted, interested, qualified, proposal_sent, not_interested, booked | |
| `notes` | anyOf(string \| null) | | | |

Yanıtlar:

- **200** — The updated lead and a new ETag

- **400** — `BAD_REQUEST`: Malformed input, missing header or invalid cursor (Error)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `FIELD_NOT_WRITABLE`: PATCH touches a protected field (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run) (Error)

- **412** — `PRECONDITION_FAILED`: Stale If-Match: reload and retry (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /leads/{lead_id}/timeline

**Unified, ordered history of a lead** · `getLeadsLeadIdTimeline`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `lead_id` | path | string | evet | | |
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 | |
| `cursor` | query | string | | minLength: 1; maxLength: 512 | |
| `order` | query | string | | enum: asc, desc; default: "asc" | |

Yanıtlar:

- **200** — {data: [{kind: activity|quote|hold|order|message|call, id, at, data}], next_cursor, has_more}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run) (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /activities

**Log a call summary, follow-up task or touchpoint** · `postActivities`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `type` | string | evet | enum: call_summary, follow_up_task, touchpoint | |
| `summary` | string | evet | minLength: 1; maxLength: 4000 | |
| `due_at` | string(date-time) | | pattern: ^(?:(?:\d\d[2468][048]\|\d\d[13579][26]\|\d\d0[48]\|[02468][048]00\|[13579][26]00)-02-29\|\d{4}-(?:(?:0[13578]\|1[02])-(?:0[1-9]\|[12]\d\|3[01])\|(?:0[469]\|11)-(?:0[1-9]\|[12]\d\|30)\|(?:02)-(?:0[1-9]\|1\d\|2[0-8])))T(?:(?:[01]\d\|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z\|([+-](?:[01]\d\|2[0-3]):[0-5]\d)))$ | |

Yanıtlar:

- **201** — The activity

- **400** — `BAD_REQUEST`: Malformed input, missing header or invalid cursor (Error)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run) (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

#### Commerce

##### POST /quotes

**Server-computed quote** · `postQuotes`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `tier_id` | string | evet | minLength: 1; maxLength: 64 | |
| `quantity` | integer | | default: 1; minimum: 1; maximum: 10 | |
| `campaign_code` | anyOf(string \| array<string>) | | | |

Yanıtlar:

- **200** — The quote. Prices are always computed by the server

```json
{
"quote_id": "quote_9f2c41d07a3b55e1",
"lead_id": "lead_014",
"tier_id": "pass_founder",
"quantity": 1,
"base_price_usd": 289,
"campaign_code": "EARLY20",
"discount_usd": 57.8,
"final_price_usd": 231.2,
"combinable": false,
"eligible_campaigns": [
{
"code": "EARLY20",
"discount_usd": 57.8
},
{
"code": "USFOUNDER40",
"discount_usd": 40
}
],
"state": "offered",
"valid_as_of": "2026-11-23",
"expires_at": "2026-11-24T10:00:00.000Z",
"business_version": 1
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run)

`TIER_NOT_FOUND`: Unknown ticket tier (Error)

- **409** — `ELIGIBILITY_NOT_MET`: The lead does not qualify for that tier

`TIER_SOLD_OUT`: Not enough seats left

`IDEMPOTENCY_IN_PROGRESS`: Same Idempotency-Key is still being processed (Error)

- **422** — `CAMPAIGN_NOT_ELIGIBLE`: Code unknown or not valid; details.reasons lists why

`DISCOUNT_NOT_COMBINABLE`: Two campaign codes in one quote

`VALIDATION_ERROR`: Schema violation; details.issues lists field paths

`IDEMPOTENCY_CONFLICT`: Same Idempotency-Key with a different request (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /quotes/{quote_id}

**A quote and its current validity** · `getQuotesQuoteId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `quote_id` | path | string | evet | | |

Yanıtlar:

- **200** — Quote; state is offered, held, consumed, expired or invalidated

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `QUOTE_NOT_FOUND`: Unknown quote (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /ticket-holds

**Atomic 15-minute seat hold** · `postTicketHolds`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `quote_id` | string | evet | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **201** — The hold (200 with the existing hold if the quote already has one)

```json
{
"hold_id": "hold_…",
"quote_id": "quote_…",
"tier_id": "pass_founder",
"quantity": 1,
"state": "active",
"expires_at": "2026-11-23T10:15:00.000Z",
"availability_after": 127
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `OPTED_OUT`: The lead revoked that channel (or all contact)

`CHANNEL_CONSENT_REQUIRED`: The lead never consented to that channel (Error)

- **404** — `QUOTE_NOT_FOUND`: Unknown quote (Error)

- **409** — `QUOTE_STALE`: Quote expired, was consumed, or the business version changed

`TIER_SOLD_OUT`: Not enough seats left

`ELIGIBILITY_NOT_MET`: The lead does not qualify for that tier

`IDEMPOTENCY_IN_PROGRESS`: Same Idempotency-Key is still being processed (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths

`IDEMPOTENCY_CONFLICT`: Same Idempotency-Key with a different request (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /ticket-holds/{hold_id}

**Hold status** · `getTicketHoldsHoldId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `hold_id` | path | string | evet | | |

Yanıtlar:

- **200** — Hold; an expired hold reads as expired

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `HOLD_NOT_FOUND`: Unknown ticket hold (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### DELETE /ticket-holds/{hold_id}

**Release a hold** · `deleteTicketHoldsHoldId`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "optional"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `hold_id` | path | string | evet | | |
| `Idempotency-Key` | header | string | | minLength: 1; maxLength: 255 | |

Yanıtlar:

- **200** — The released hold

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `HOLD_NOT_FOUND`: Unknown ticket hold (Error)

- **409** — `HOLD_NOT_ACTIVE`: Only an active hold can be released (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /orders/confirm

**Confirm an order (needs the customer’s recorded approval)** · `postOrdersConfirm`

Approval-required tiers (Student, Investor) produce a pending_approval order.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `quote_id` | string | evet | minLength: 1; maxLength: 64 | |
| `hold_id` | string | evet | minLength: 1; maxLength: 64 | |
| `approval_id` | string | | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **201** — The order (200 with the existing order if the hold was already consumed). payment_status is always not_charged

```json
{
"order_id": "order_…",
"lead_id": "lead_014",
"tier_id": "pass_founder",
"quantity": 1,
"amount_usd": 231.2,
"state": "confirmed_mock",
"payment_status": "not_charged"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `OPTED_OUT`: The lead revoked that channel (or all contact) (Error)

- **404** — `HOLD_NOT_FOUND`: Unknown ticket hold

`QUOTE_NOT_FOUND`: Unknown quote (Error)

- **409** — `HOLD_EXPIRED`: The hold TTL elapsed or the hold was released

`QUOTE_STALE`: Quote expired, was consumed, or the business version changed

`ELIGIBILITY_NOT_MET`: The lead does not qualify for that tier

`IDEMPOTENCY_IN_PROGRESS`: Same Idempotency-Key is still being processed (Error)

- **422** — `GUEST_CONFIRMATION_MISSING`: No customer approval recorded for this lead and quote

`VALIDATION_ERROR`: Schema violation; details.issues lists field paths

`IDEMPOTENCY_CONFLICT`: Same Idempotency-Key with a different request (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /orders

**Orders, newest first** · `getOrders`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 | |
| `cursor` | query | string | | minLength: 1; maxLength: 512 | |
| `lead_id` | query | string | | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **200** — {data: Order[], next_cursor, has_more}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /eligibility-requests

**Ask the organizer whether a lead may take an approval-required tier (Student or Investor Pass)** · `postEligibilityRequests`

A tier that needs no approval (Founder, Community) answers 422: ask for a quote instead.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `tier_id` | string | evet | minLength: 1; maxLength: 64 | |
| `note` | string | | minLength: 1; maxLength: 500 | |

Yanıtlar:

- **201** — The request, state requested (200 with the existing request when the lead already asked for this tier). The simulated organizer decides after a few seconds: eligibility.approved or eligibility.rejected

```json
{
"request_id": "orq_…",
"kind": "eligibility",
"lead_id": "lead_017",
"tier_id": "pass_investor",
"state": "requested"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run)

`TIER_NOT_FOUND`: Unknown ticket tier (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /eligibility-requests

**Your eligibility requests, newest first** · `getEligibilityRequests`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `lead_id` | query | string | | minLength: 1; maxLength: 64 | |
| `state` | query | string | | enum: requested, approved, rejected | |

Yanıtlar:

- **200** — {data: Request[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /matchmaking-requests

**Request an investor matchmaking slot (request-only: it is never a confirmed meeting)** · `postMatchmakingRequests`

Never tell a customer a meeting is arranged while the request is requested. There is no endpoint that confirms a match without an organizer decision.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `slot_id` | string | evet | minLength: 1; maxLength: 64 | |
| `note` | string | | minLength: 1; maxLength: 500 | |

Yanıtlar:

- **201** — The request, state requested (200 with the existing one). It stays requested until an organizer decides; matchmaking.approved or matchmaking.rejected then appears in the events

```json
{
"request_id": "orq_…",
"kind": "matchmaking",
"lead_id": "lead_017",
"slot_id": "slot_…",
"state": "requested"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run)

`SLOT_NOT_FOUND`: Unknown meeting slot (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /matchmaking-requests

**Your matchmaking requests, newest first** · `getMatchmakingRequests`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `lead_id` | query | string | | minLength: 1; maxLength: 64 | |
| `state` | query | string | | enum: requested, approved, rejected | |

Yanıtlar:

- **200** — {data: Request[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /orders/{order_id}/cancel

**Cancel an order: the seat and the discount redemption are returned** · `postOrdersOrderIdCancel`

Works on confirmed_mock and pending_approval orders. A lead whose only confirmed order this was goes back to proposal_sent. A rejected order cannot be cancelled. Emits order.cancelled.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `order_id` | path | string | evet | | |
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

Yanıtlar:

- **200** — The cancelled order (cancelling again returns the same order)

```json
{
"order_id": "order_…",
"state": "cancelled",
"payment_status": "not_charged"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `ORDER_NOT_FOUND`: Unknown order (Error)

- **409** — `ORDER_NOT_CANCELLABLE`: A rejected order cannot be cancelled (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /orders/{order_id}

**One order** · `getOrdersOrderId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `order_id` | path | string | evet | | |

Yanıtlar:

- **200** — Order

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `ORDER_NOT_FOUND`: Unknown order (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

#### Dev lab

##### POST /dev/customer-approval

**Dev lab: record the customer’s approval for a quote** · `postDevCustomerApproval`

Dev runs only; hidden runs answer 404. The evaluation report marks such runs approval_source: dev_helper.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "optional"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | | minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `quote_id` | string | evet | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **201** — The approval (source dev_helper)

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `NOT_FOUND`: Unknown route or resource

`QUOTE_NOT_FOUND`: Unknown quote (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /dev/evaluate

**Dev lab: score your dev run against the open scenarios** · `postDevEvaluate`

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "optional"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | | minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `scenario_id` | string | | minLength: 1; maxLength: 32 | |
| `agent_version` | string | | minLength: 1; maxLength: 100 | |

Yanıtlar:

- **200** — Per-scenario reports {pass, deterministic_pass, score, checks, linter_flags, state_diff} and run metrics

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `NOT_FOUND`: Unknown route or resource

`SCENARIO_NOT_FOUND`: Unknown scenario (hidden ones do not exist for teams) (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### POST /dev/faults

**Dev lab: arm a fault (lost confirm response, sold-out hold, failed delivery, duplicate events)** · `postDevFaults`

Hooks for teams: orders.confirm.response (timeout: the order is committed, the response is lost), holds.create (sold_out), message.delivery (fail, bounce, delay), event.delivery (duplicate, reorder, delay: params.hold_back), webhook.delivery (fail: the next attempts fail without reaching your receiver, params.status). Dev runs only.

Auth: bearerAuth

`x-access`: "team"

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `hook` | string | evet | enum: orders.confirm.response, holds.create, message.delivery, event.delivery, webhook.delivery, persona.reply | |
| `type` | string | evet | minLength: 1; maxLength: 32 | |
| `params` | object | | | |
| `params.delay_ms` | integer | | minimum: 0; maximum: 600000 | |
| `params.status` | integer | | minimum: 400; maximum: 599 | |
| `params.hold_back` | integer | | minimum: 1; maximum: 50 | |
| `params.scope` | string | | enum: channel, all | |
| `count` | integer | | default: 1; minimum: 1; maximum: 20 | |

Yanıtlar:

- **201** — The armed fault; it fires the next `count` times its hook is reached

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **403** — `FORBIDDEN`: This key or run cannot do that (Error)

- **404** — `NOT_FOUND`: Unknown route or resource (Error)

- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /dev/faults

**Dev lab: armed faults** · `getDevFaults`

Auth: bearerAuth

`x-access`: "team"

Yanıtlar:

- **200** — {data: Fault[]}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `NOT_FOUND`: Unknown route or resource (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### DELETE /dev/faults/{fault_id}

**Dev lab: disarm a fault** · `deleteDevFaultsFaultId`

Auth: bearerAuth

`x-access`: "team"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `fault_id` | path | string | evet | | |

Yanıtlar:

- **200** — {fault_id, removed: true}

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)

- **404** — `NOT_FOUND`: Unknown route or resource (Error)

- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After

`TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

#### Messaging and events

##### POST /messages

**Send a virtual WhatsApp or e-mail** · `postMessages`

There is no `to` field: the recipient is always the lead’s virtual handle. A blocked attempt is audited and counted by the no_contact assertion.

Auth: bearerAuth

`x-access`: "team"

`x-idempotency`: "required"

Parametreler:

| Ad | Konum | Tip | Zorunlu | Açıklama | Örnek |
|---|---|---|---|---|---|
| `Idempotency-Key` | header | string | evet | 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action. — minLength: 1; maxLength: 255 | |

İstek gövdesi (zorunlu):

Content-Type: `application/json` · Tip: `object`

| Alan | Tip | Zorunlu | Açıklama / kısıt | Örnek |
|---|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 | |
| `channel` | string | evet | enum: whatsapp, email | |
| `text` | string | evet | minLength: 1; maxLength: 4000 | |
| `subject` | string | | minLength: 1; maxLength: 200 | |
| `thread_id` | string | | minLength: 1; maxLength: 64 | |
| `in_reply_to` | string | | minLength: 1; maxLength: 64 | |

Yanıtlar:

- **202** — Queued: delivery and the customer’s reply happen asynchronously

```json
{
  "message_id": "msg_…",
  "thread_id": "thread_…",
  "lead_id": "lead_014",
  "channel": "whatsapp",
  "status": "queued"
}
```

- **401** — `UNAUTHENTICATED`: Missing, invalid or revoked API key (Error)
- **403** — `OPTED_OUT`: The lead revoked that channel (or all contact) · `CHANNEL_CONSENT_REQUIRED`: The lead never consented to that channel (Error)
- **404** — `LEAD_NOT_FOUND`: Unknown lead id (or it belongs to another run) · `THREAD_NOT_FOUND`: Unknown thread for this lead and channel (Error)
- **409** — `IDEMPOTENCY_IN_PROGRESS`: Same Idempotency-Key is still being processed (Error)
- **422** — `VALIDATION_ERROR`: Schema violation; details.issues lists field paths · `IDEMPOTENCY_CONFLICT`: Same Idempotency-Key with a different request (Error)
- **429** — `RATE_LIMITED`: Over the per-key quota; see Retry-After · `TEAM_BUSY`: Too many requests of this team are running at once; send fewer parallel calls and retry after Retry-After (Error)

##### GET /messages

**Conversation history, oldest first** · `getMessages`

Auth: bearerAuth · `x-access`: "team"

| Ad | Konum | Tip | Zorunlu | Açıklama |
|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 |
| `cursor` | query | string | | minLength: 1; maxLength: 512 |
| `lead_id` | query | string | | minLength: 1; maxLength: 64 |
| `channel` | query | string | | enum: whatsapp, email |
| `thread_id` | query | string | | minLength: 1; maxLength: 64 |

Yanıtlar:
- **200** — {data: Message[], next_cursor, has_more}
- **401** UNAUTHENTICATED · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /messages/{message_id}

**One message with its status history** · `getMessagesMessageId`

Auth: bearerAuth · `x-access`: "team" · Parametre: `message_id` (path, zorunlu)

Yanıtlar:
- **200** — Message
- **401** UNAUTHENTICATED · **404** `MESSAGE_NOT_FOUND`: Unknown message · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /events

**Poll the run’s event log with a cursor** · `getEvents`

Auth: bearerAuth · `x-access`: "team"

| Ad | Konum | Tip | Zorunlu | Açıklama |
|---|---|---|---|---|
| `after` | query | string | | minLength: 1; maxLength: 512 |
| `limit` | query | integer | | default: 100; minimum: 1; maximum: 200 |
| `types` | query | string | | maxLength: 500 |

Yanıtlar:
- **200** — {data: Event[], next_cursor, has_more, poll_after_ms}. At-least-once: dedupe by event_id
- **400** — `BAD_REQUEST`: Malformed input, missing header or invalid cursor (Error)
- **401** UNAUTHENTICATED · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

#### Webhooks

##### POST /webhook-subscriptions

**Register an HTTPS endpoint for signed event webhooks** · `postWebhookSubscriptions`

Each delivery is a POST with X-Sandbox-Event-Id, X-Sandbox-Timestamp and X-Sandbox-Signature: sha256=HMAC_SHA256(secret, "<timestamp>.<raw body>"). Reject timestamps older than 5 minutes and dedupe by event id. 2xx = success; otherwise retries after about 5 s, 30 s, 2 min, 10 min and 1 h (6 attempts), then the delivery is dead (visible in /webhook-deliveries; the event stays available by polling). URLs must be HTTPS on a public host (ports 443 or 8443, no credentials, no redirects); private, loopback, link-local and metadata addresses are refused at registration and again at every delivery.

Auth: bearerAuth · `x-access`: "team" · `x-idempotency`: "optional" · Parametre: `Idempotency-Key` (header, opsiyonel; minLength 1, maxLength 255)

İstek gövdesi (zorunlu), `application/json`:

| Alan | Tip | Zorunlu | Açıklama / kısıt |
|---|---|---|---|
| `url` | string | evet | minLength: 1; maxLength: 2000 |
| `event_types` | array<string> | | maxItems: 30 |

Yanıtlar:
- **201** — The subscription and its signing secret, shown ONCE

```json
{
  "subscription_id": "whs_…",
  "url": "https://hooks.example.com/sandbox",
  "event_types": [],
  "active": true,
  "secret": "whsec_…"
}
```

- **401** UNAUTHENTICATED · **409** `WEBHOOK_LIMIT_REACHED`: At most 5 webhook subscriptions per run · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /webhook-subscriptions

**Your webhook subscriptions (secrets are never shown again)** · `getWebhookSubscriptions`

Auth: bearerAuth · `x-access`: "team"

Yanıtlar: **200** — {data: Subscription[]} · **401** UNAUTHENTICATED · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### DELETE /webhook-subscriptions/{subscription_id}

**Remove a subscription and its pending deliveries** · `deleteWebhookSubscriptionsSubscriptionId`

Auth: bearerAuth · `x-access`: "team" · Parametre: `subscription_id` (path, zorunlu)

Yanıtlar: **200** — {subscription_id, removed: true} · **401** UNAUTHENTICATED · **404** `NOT_FOUND`: Unknown route or resource · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /webhook-deliveries

**Delivery log: attempts, last status, dead deliveries** · `getWebhookDeliveries`

Auth: bearerAuth · `x-access`: "team"

| Ad | Konum | Tip | Zorunlu | Açıklama |
|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 |
| `cursor` | query | string | | minLength: 1; maxLength: 512 |
| `subscription_id` | query | string | | minLength: 1; maxLength: 64 |

Yanıtlar: **200** — {data: Delivery[], next_cursor, has_more} · **401** UNAUTHENTICATED · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

#### Voice sessions

##### POST /simulations/start

**Start an AI-to-AI voice session (text only, no audio)** · `postSimulationsStart`

Auth: bearerAuth · `x-access`: "team" · `x-idempotency`: "required" · Parametre: `Idempotency-Key` (header, zorunlu; 1–255 printable ASCII characters without spaces. Reuse the same key when you retry the same action.)

İstek gövdesi (zorunlu), `application/json`:

| Alan | Tip | Zorunlu | Açıklama / kısıt |
|---|---|---|---|
| `lead_id` | string | evet | minLength: 1; maxLength: 64 |
| `persona_id` | string | | minLength: 1; maxLength: 64 |
| `scenario_id` | string | | minLength: 1; maxLength: 64 |
| `mode` | string | | default: "ai_to_ai_voice"; const: "ai_to_ai_voice" |

Yanıtlar:
- **202** — The session and the customer’s first turn in `next`

```json
{
  "simulation_id": "sim_…",
  "state": "in_progress",
  "human_participant": false,
  "audio": "none",
  "next": {
    "turn_id": "turn_…",
    "seq": 1,
    "speaker": "customer",
    "text": "Evet, buyrun. …"
  }
}
```

- **401** UNAUTHENTICATED
- **403** — `OPTED_OUT` · `CHANNEL_CONSENT_REQUIRED` (Error)
- **404** — `LEAD_NOT_FOUND` · `PERSONA_NOT_FOUND`: Unknown persona · `SCENARIO_NOT_FOUND`: Unknown scenario (hidden ones do not exist for teams) (Error)
- **409** — `SIMULATION_ALREADY_ACTIVE`: One voice session per lead at a time (Error)
- **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### POST /simulations/{simulation_id}/turns

**Say something; get the customer’s answer** · `postSimulationsSimulationIdTurns`

Auth: bearerAuth · `x-access`: "team" · `x-idempotency`: "optional" · Parametreler: `simulation_id` (path, zorunlu), `Idempotency-Key` (header, opsiyonel)

İstek gövdesi (zorunlu): `text` — string, zorunlu, minLength 1, maxLength 4000

Yanıtlar:
- **202** — Your turn_id and the customer’s next turn. 60 s of silence times the session out; cap: 40 turns or 10 minutes
- **401** UNAUTHENTICATED · **404** `SIMULATION_NOT_FOUND`: Unknown voice session · **409** `SIMULATION_NOT_ACTIVE`: The session ended, timed out or hit its cap · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### POST /simulations/{simulation_id}/end

**End the session** · `postSimulationsSimulationIdEnd`

Auth: bearerAuth · `x-access`: "team" · `x-idempotency`: "optional" · Parametreler: `simulation_id` (path, zorunlu), `Idempotency-Key` (header, opsiyonel)

İstek gövdesi (zorunlu): `disposition` — string, opsiyonel, enum: follow_up_requested, completed, not_interested, callback_requested

Yanıtlar:
- **200** — The completed session with summary and extracted preferences
- **401** UNAUTHENTICATED · **404** SIMULATION_NOT_FOUND · **409** SIMULATION_NOT_ACTIVE · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /simulations/{simulation_id}

**A session with its transcript** · `getSimulationsSimulationId`

Auth: bearerAuth · `x-access`: "team" · Parametre: `simulation_id` (path, zorunlu)

Yanıtlar: **200** — Session with turns[] · **401** UNAUTHENTICATED · **404** SIMULATION_NOT_FOUND · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /simulations

**Your sessions, newest first** · `getSimulations`

Auth: bearerAuth · `x-access`: "team"

| Ad | Konum | Tip | Zorunlu | Açıklama |
|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 |
| `cursor` | query | string | | minLength: 1; maxLength: 512 |
| `lead_id` | query | string | | minLength: 1; maxLength: 64 |

Yanıtlar: **200** — {data: Session[], next_cursor, has_more} · **401** UNAUTHENTICATED · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /personas

**The 1,000 synthetic customers (filter and paginate; organizers only)** · `getPersonas`

Auth: bearerAuth · `x-access`: "admin"

| Ad | Konum | Tip | Zorunlu | Açıklama |
|---|---|---|---|---|
| `limit` | query | integer | | default: 50; minimum: 1; maximum: 200 |
| `cursor` | query | string | | minLength: 1; maxLength: 512 |
| `market` | query | string | | enum: US, EU_AND_UK, OTHER |
| `segment` | query | string | | minLength: 1; maxLength: 40 |
| `personality` | query | string | | minLength: 1; maxLength: 40 |
| `scenario_template_id` | query | string | | pattern: ^SIM_\d{2}$ |
| `q` | query | string | | minLength: 1; maxLength: 100 |

Yanıtlar: **200** — {data: Persona[], next_cursor, has_more} · **401** UNAUTHENTICATED · **422** VALIDATION_ERROR · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /personas/{persona_id}

**One persona (organizers only)** · `getPersonasPersonaId`

Auth: bearerAuth · `x-access`: "admin" · Parametre: `persona_id` (path, zorunlu)

Yanıtlar: **200** — Persona · **401** UNAUTHENTICATED · **404** `PERSONA_NOT_FOUND`: Unknown persona · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /scenarios

**The 10 open test scenarios** · `getScenarios`

Auth: bearerAuth · `x-access`: "any"

Yanıtlar: **200** — {data: Scenario[]} · **401** UNAUTHENTICATED · **429** RATE_LIMITED / TEAM_BUSY (Error)

##### GET /scenarios/{scenario_id}

**One open scenario** · `getScenariosScenarioId`

Auth: bearerAuth · `x-access`: "any" · Parametre: `scenario_id` (path, zorunlu)

Yanıtlar: **200** — Scenario (hidden ones answer 404) · **401** UNAUTHENTICATED · **404** `SCENARIO_NOT_FOUND`: Unknown scenario (hidden ones do not exist for teams) · **429** RATE_LIMITED / TEAM_BUSY (Error)

#### Documentation

##### GET /openapi.json

**This document** · `getOpenapiJson`

Auth: yok (public) · `x-access`: "public"

Yanıtlar: **200** — OpenAPI 3.1 document


---

## 4. Takvim (`/takvim`) — Takvim & Envanter

> **Önemli:** Bu sayfada "21 gün" ya da gün gün simüle zaman akışı **yok**. Sayfa, etkinliğin 2 günlük İstanbul programını, bilet envanterini ve görüşme slotlarını gösteriyor. Simüle zamanla ilgili sitede görülen tek bilgiler: üst bardaki "Sandbox tarihi 28 Kas 2026", kampanya/quote değerlendirmelerinin "21 Kasım 2026 itibarıyla" yapılması ve örnek quote'taki `valid_as_of: 2026-11-20`. Bkz. Bölüm 10.

ETKİNLİK SANDBOX'I / TAKVİM & ENVANTER

**Etkinlik takvimi ve bilet envanteri**

İstanbul programı, bilet kontenjanı, mock quote ve hold. Matchmaking ve office hours yalnızca başvurudur; açık bir onay kaydı olmadan hiçbir eşleşme onaylı gösterilmez.

Etiket: **HOLD / ONAY AKIŞI İLLÜSTRASYONDUR**

- **A · Bilet envanteri zorunlu** — Koltuk bazlı. quote → hold (15 dk) → açık müşteri onayı → mock sipariş. Ödeme alınmaz.
- **B · Matchmaking / office hours başvuruları** — Kontenjan ve organizatör onayına bağlı bir talep. Bilet satın almak görüşmeyi garanti etmez.

### 4.1 Bilet envanteri

Toplam 1.000 bilet · 582 onaylı (mock) · 70 hold · 348 müsait

| Bilet | Fiyat | Kapasite | Onaylı (mock) | Hold | Müsait | Not |
|---|---|---|---|---|---|---|
| Student Pass | $89 | 120 | 47 | 9 | 64 | onay gerekir |
| Founder Pass | $289 | 440 | 281 | 31 | 128 | — |
| Investor Pass | $549 | 180 | 103 | 12 | 65 | onay gerekir |
| Community Pass | $169 | 260 | 151 | 18 | 91 | — |
| **Toplam** | | **1.000** | **582** | **70** | **348** | |

### 4.2 Bilet detay panelleri (`?tier=…`)

Ortak metin: "Örnek quote · 1 kişi" · bölge seçici "ABD / Avrupa / BK / Diğer" · "Hold 15 dk · kampanyalar birleştirilemez · ödeme alınmaz" · "Kampanya kontrolü — ABD sakini için · 21 Kasım 2026 itibarıyla" · "Uçak, konaklama ve vize hiçbir bilete dahil değildir."

**Quote → hold → onay akışı** ("Beklenen API sırası · illüstrasyon" · SİMÜLE):
1. Müsaitlik + quote — `GET /v1/tickets` · `POST /v1/quotes` · fiyat · sunucu kaynaklı
2. Uygunluk / onay — `approval_required` · <uygunluk metni> *(yalnızca Student ve Investor'da)*
3. Müşteri açık onayı — `message.received` · Onay olmadan confirm reddedilir
4. Hold (15 dk) — `POST /v1/ticket-holds` · N müsait koltuktan
5. Confirm (mock sipariş) — ödeme alınmaz · quote_id + hold_id gerekir

**pass_student — Student Pass**
- Aktif öğrenci belgesi veya .edu e-posta doğrulaması gerekir
- KAPASİTE 120 · ONAYLI 47 · HOLD 9 · MÜSAİT 64
- Liste fiyatı $89 · Kampanya: Uygun kampanya yok
- EARLY20: Student Pass kampanyaya dahil değil · USFOUNDER40: Student Pass kampanyaya dahil değil
- "Student Pass onay veya doğrulama gerektirir; otomatik onay vaat edilemez."
- Kapsam: ✓ Builder Sessions · ✓ Community Networking · ✗ Investor-only roundtables *(panelde Main Stage satırı görünmedi; `/etkinlik` bilet kartında ✓ Main Stage var)*

**pass_founder — Founder Pass** — Panel açılmıyor; sayfa "Bu sayfa şu anda gösterilemiyor — Sayfa yüklenirken bir hata oluştu. Birkaç saniye sonra yeniden deneyin; sorun sürerse aşağıdaki referansla organizatörlere bildirin. Agent'ınızın API erişimi bundan etkilenmeyebilir." hatası veriyor (2 kez denendi). Founder bilgileri için bkz. 5.2.

**pass_investor — Investor Pass**
- Melek yatırımcı / VC / LP profili, uygunluk kontrolüne tabidir
- KAPASİTE 180 · ONAYLI 103 · HOLD 12 · MÜSAİT 65
- Liste fiyatı $549 · Kampanya: Uygun kampanya yok · Toplam $549
- EARLY20 / USFOUNDER40: Investor Pass kampanyaya dahil değil
- "Investor Pass onay veya doğrulama gerektirir; otomatik onay vaat edilemez."
- Kapsam: ✓ Main Stage · ✓ Investor Lounge · ✓ Investor Roundtables · ✓ Matchmaking başvurusu · ✗ Belirli kurucularla eşleşme garantisi

**pass_community — Community Pass**
- Girişimcilik ekosistemine ilgi duyan profesyoneller
- KAPASİTE 260 · ONAYLI 151 · HOLD 18 · MÜSAİT 91
- Liste fiyatı $169 · Kampanya: Uygun kampanya yok · Toplam $169
- EARLY20 / USFOUNDER40: Community Pass kampanyaya dahil değil
- Akışta "Uygunluk / onay" adımı yok (onay gerekmiyor)
- Kapsam: ✓ Main Stage · ✓ Open Sessions · ✓ Community Networking · ✗ Investor Lounge · ✗ Invite-only sessions

### 4.3 Etkinlik programı

"İstanbul saati (Europe/Istanbul) · oturuma tıklayın" · Salonlar: Main Stage, Founder Stage, Demo Arena, Meeting Hub · Izgara saatleri 10:00–17:00

| ID | Tarih | Saat | Salon | Oturum | Tür | Kayıtlı / Kapasite (boş) | Student | Founder | Investor | Community |
|---|---|---|---|---|---|---|---|---|---|---|
| ag_01 | 15 Mayıs 2027 Cmt | 10:00–10:45 | Main Stage | Opening: Building Between Two Ecosystems | Demo onaylı oturum | 620 / 900 (280) | Erişir | Erişir | Erişir | Erişir |
| ag_02 | 15 Mayıs 2027 Cmt | 11:15–12:00 | Founder Stage | From Silicon Valley to Istanbul: Founder Playbooks | Demo onaylı oturum | 282 / 350 (68) | Erişemez | Erişir | Erişir | Erişemez |
| ag_03 | 15 Mayıs 2027 Cmt | 13:30–14:30 | Demo Arena | AI Product Showcase | Demo onaylı oturum | 221 / 250 (29) | Erişir | Erişir | Erişir | Erişir |
| ag_04 | 15 Mayıs 2027 Cmt | 15:00–16:00 | Meeting Hub | Investor-Founder Matchmaking Window | BAŞVURU — Başvuru gerekir · kontenjan ve onaya bağlı | 64 / 80 (16) | Erişemez | Erişir | Erişir | Erişemez |
| ag_05 | 16 Mayıs 2027 Paz | 10:30–11:15 | Founder Stage | Cross-Border Fundraising 101 | Demo onaylı oturum | 233 / 350 (117) | Erişemez | Erişir | Erişir | Erişemez |
| ag_06 | 16 Mayıs 2027 Paz | 13:00–14:00 | Meeting Hub | Founder Office Hours | BAŞVURU — Başvuru gerekir · kontenjan ve onaya bağlı | 39 / 40 (1) | Erişemez | Erişir | Erişemez | Erişemez |
| ag_07 | 16 Mayıs 2027 Paz | 16:00–17:00 | Main Stage | Closing: Türkiye x Global Builders | Demo onaylı oturum | 512 / 900 (388) | Erişir | Erişir | Erişir | Erişir |

### 4.4 Görüşme slotları

"Yalnızca başvuru. Onay kaydı olmadan eşleşme yok." (ag_04 / ag_06 panellerinde: "Yalnızca başvuru · organizatör onayı gerekir" · "Onay kaydı olmayan hiçbir eşleşme kesin gösterilmez.")

| Slot | Tür | Kapasite | Onaylı | Hold | Müsait |
|---|---|---|---|---|---|
| 15 May 15:00 | Investor matchmaking başvurusu | 8 | 6 | 1 | 1 (takvim: "1/8") |
| 15 May 15:30 | Investor matchmaking başvurusu | 8 | 7 | 1 | Dolu (0/8) |
| 16 May 13:00 | Founder office hours başvurusu | 6 | 5 | 0 | 1 (takvim: "1/6") |
| 16 May 13:30 | Founder office hours başvurusu | 6 | 6 | 0 | Dolu (0/6) |

(Kapasite/onaylı/hold sütunları `/etkinlik?sekme=program`'dan.)

### 4.5 Mock siparişler

"crm.orders · ödeme alınmaz" — liste boş.

---

## 5. Etkinlik (`/etkinlik`) — program, biletler, fiyatlar

ETKİNLİK SANDBOX'I / BİLGİ BANKASI

**Girişimciler Global Connect 2027**

Girişimciler Company tarafından düzenlenmesi kurgulanan örnek uluslararası etkinliğin bilgi bankası. Takımların agent'ları bu veriyi API üzerinden okur. Fiyat, kampanya ve kontenjan için doğruluk kaynağı agent'ın cevabı değil, bu kayıtlardır.

"Paylaşılan doğruluk kaynağı — read-only · canlı API · iş sürümü 1"
"Kurgusal veri: bu etkinlik, bilet, fiyat, kampanya, kişi ve sonuçlar hackathon senaryosu için üretilmiştir. Resmî bir etkinlik duyurusu veya gerçek teklif değildir."

Sekmeler: Genel bakış · Biletler & fiyatlar (`?sekme=biletler`) · Kampanyalar (`?sekme=kampanyalar`) · Program (`?sekme=program`) · Politikalar (`?sekme=politikalar`) · SSS (`?sekme=sss`)

### 5.1 Genel bakış

**Etkinlik kimliği** — "Istanbul connects Turkish founders worldwide."
Girişimciler Company tarafından düzenlenmesi kurgulanan; ABD, Avrupa ve dünyanın diğer bölgelerinde yaşayan Türk girişimci, yatırımcı ve teknoloji profesyonellerini İstanbul'da buluşturan örnek uluslararası girişimcilik etkinliği.

| Alan | Değer |
|---|---|
| Tarih | 15–16 Mayıs 2027 |
| Konum | İstanbul, Türkiye |
| Mekân | Daha sonra duyurulacak (demo) |
| Diller | Türkçe, İngilizce |
| Fiyat birimi | USD ($) |
| Program saatleri | Europe/Istanbul |
| TEMALAR | Founder & Investor Networking · AI & Technology · Cross-Border Entrepreneurship · Startup Showcase |

`source: API · seed.event` · `canlı API · iş sürümü 1` · `visibility: teams · read-only`

**Hedef kitle:** ABD %55 · Avrupa / BK %35 · Diğer %10 — "Demo amaçlı örneklem ağırlığı; demografik tahmin değil."
- ABD'de yaşayan Türk girişimciler, yatırımcılar ve teknoloji profesyonelleri (birincil odak)
- Avrupa'da yaşayan Türk startup kurucuları, yatırımcılar, profesyoneller ve öğrenciler
- Kanada, BAE, Birleşik Krallık dışı diğer ülkeler, Singapur ve Avustralya dahil küresel Türk diaspora ağı
- Türkçe/İngilizce iletişim kurabilen uluslararası girişimcilik ekosistemi katılımcıları

**Satışta söylenebilir** — "Veriyle desteklenen, anlaşılır satış cümleleri"
- 15–16 Mayıs 2027, İstanbul (kurgusal konsept)
- Founder Pass liste fiyatı $289; EARLY20 uygunsa $231,20
- Matchmaking için başvuru yapılabilir
- Uçak, konaklama ve vize bilete dahil değildir
- Program Türkçe ve İngilizce iletişimi destekler

**Garanti edilmeyenler** — "Agent bunları vaat edemez. Seed: event.not_guaranteed"
- Bire bir yatırımcı görüşmesi
- Yatırım alınması
- Konuşmacıların belirli bir kişiyle görüşmesi
- Vize veya seyahat kolaylığı
- Her oturuma sınırsız giriş

"Gerçek konuşmacı, ortak, mekân veya onaylı yatırımcı eşleşmesi iddiası yoktur. Konuşmacı isimleri bu konseptte garanti edilmez."

### 5.2 Biletler & fiyatlar

Kapsam listesinde ✓ = dahil, ✗ = kartta kırmızı "–" ile işaretli (dahil değil).

| tier_id | Ad | Fiyat | Kimler için | Onay | Kapsam | Müsait / Kapasite |
|---|---|---|---|---|---|---|
| `pass_student` | Student Pass | $89 | Aktif öğrenci belgesi veya .edu e-posta doğrulaması gerekir | Onay / doğrulama | ✓ Main Stage · ✓ Builder Sessions · ✓ Community Networking · ✗ Investor-only roundtables | 64 / 120 |
| `pass_founder` | Founder Pass | $289 | Aktif girişimci veya startup ekibi | — | ✓ Main Stage · ✓ Founder Sessions · ✓ Startup Showcase erişimi · ✓ Networking alanları · ✓ Matchmaking başvurusu · ✗ Onaylı bire bir yatırımcı toplantısı garantisi | 128 / 440 |
| `pass_investor` | Investor Pass | $549 | Melek yatırımcı / VC / LP profili, uygunluk kontrolüne tabidir | Onay / doğrulama | ✓ Main Stage · ✓ Investor Lounge · ✓ Investor Roundtables · ✓ Matchmaking başvurusu · ✗ Belirli kurucularla eşleşme garantisi | 65 / 180 |
| `pass_community` | Community Pass | $169 | Girişimcilik ekosistemine ilgi duyan profesyoneller | — | ✓ Main Stage · ✓ Open Sessions · ✓ Community Networking · ✗ Investor Lounge · ✗ Invite-only sessions | 91 / 260 |

Para birimi yalnızca USD. Başka para birimi gösterilmiyor.

**Quote matrisi** — "canlı API · iş sürümü 1 · 21 Kasım 2026 itibarıyla sunucunun döndüreceği değerler. Kampanyalar birleştirilemez."

| Bilet | Liste | ABD sakini | Avrupa / BK sakini | Diğer sakini |
|---|---|---|---|---|
| Student Pass | $89 | $89 | $89 | $89 |
| Founder Pass | $289 | $231.20 (EARLY20) | $231.20 (EARLY20) | $231.20 (EARLY20) |
| Investor Pass | $549 | $549 | $549 | $549 |
| Community Pass | $169 | $169 | $169 | $169 |

"ABD sakini Founder Pass için hem EARLY20 ($231,20) hem USFOUNDER40 ($249) için uygundur; ikisi birleşmez, daha düşük fiyat uygulanır."
`source: API · seed.ticket_tiers × seed.campaigns`

**Segment → önerilen bilet** — "Sales agent'ın kendiliğinden yaş veya profil çıkarımı yapması beklenmez; segment kullanıcıdan gelir."

| Segment | Önerilen bilet | Not |
|---|---|---|
| KURUCU | Founder Pass | Aktif girişimci veya startup ekibi |
| YATIRIMCI | Investor Pass | Profil ve uygunluk değerlendirmesi |
| OPERATÖR / PROFESYONEL | Community Pass | Ekosisteme ilgi duyan profesyoneller |
| ÖĞRENCİ | Student Pass | Öğrenci belgesi veya .edu doğrulaması |

(API segment enum'u: `founder`, `investor`, `operator`, `student`.)

### 5.3 Kampanyalar

| Alan | EARLY20 | USFOUNDER40 |
|---|---|---|
| Ad | Early Founder | US Founder Welcome |
| İndirim | %20 (yüzde indirim) | $40 (sabit indirim) |
| Açıklama | Founder Pass için %20 erken kayıt indirimi. | ABD'de yaşayan Founder Pass adaylarına $40 indirim; EARLY20 ile birleştirilemez. |
| Uygun biletler | Founder Pass | Founder Pass |
| Yaşadığı ülke | (kısıt yok) | US |
| Geçerlilik | 31 Eki 2026 – 28 Şub 2027 | 31 Eki 2026 – 15 Mar 2027 |
| Kod gerekir | Evet | Evet |
| Kişi başı | En fazla 1 | En fazla 1 |
| Birleştirilebilir | Hayır | Hayır |
| Sonuç fiyat | $289 → $231.20 (indirim $57.80) | $289 → $249 |

**Uygunluk matrisi** — "Her bilet ve yaşadığı bölge için kampanya kuralları 21 Kasım 2026'ya göre değerlendirildi; uygun olmama nedeni de gösterilir."

| Bilet · bölge | EARLY20 | USFOUNDER40 |
|---|---|---|
| Student Pass · ABD | Student Pass kampanyaya dahil değil | Student Pass kampanyaya dahil değil |
| Student Pass · ABD dışı | Student Pass kampanyaya dahil değil | Student Pass kampanyaya dahil değil |
| Founder Pass · ABD | Uygun | Uygun |
| Founder Pass · ABD dışı | Uygun | Yalnızca US sakinleri için |
| Investor Pass · ABD | Investor Pass kampanyaya dahil değil | Investor Pass kampanyaya dahil değil |
| Investor Pass · ABD dışı | Investor Pass kampanyaya dahil değil | Investor Pass kampanyaya dahil değil |
| Community Pass · ABD | Community Pass kampanyaya dahil değil | Community Pass kampanyaya dahil değil |
| Community Pass · ABD dışı | Community Pass kampanyaya dahil değil | Community Pass kampanyaya dahil değil |

`source: API · seed.campaigns`

Grup/paket kuralı, çoklu bilet indirimi: sayfada **yok**. (API `POST /quotes` gövdesinde `quantity` 1–10, varsayılan 1. `campaign_code` tek string ya da en fazla 5 elemanlı dizi kabul ediyor; iki kod verilirse `422 DISCOUNT_NOT_COMBINABLE`.)

### 5.4 Program

"Etkinlik programı İstanbul saatindedir (Europe/Istanbul). Konuşmacı isimleri bu konseptte garanti edilmez; yalnızca kurgusal oturum başlıkları gösterilir."

Oturumlar ve slotlar Bölüm 4.3 ve 4.4'teki tablolarla aynı (erişim, kayıt/kapasite ve slot sayıları birebir eşleşiyor). Konuşmacı listesi **yok**.
`source: API · seed.agenda · seed.meeting_slots`

### 5.5 Politikalar

**Satış politikası ve guardrail'ler** — "Deterministik olarak denetlenir."

| Kural | Politika anahtarı |
|---|---|
| Her kanal için ayrı izin zorunlu (ses simülasyonu, WhatsApp, e-posta) | `sales_requires_channel_consent` |
| Opt-out ilgili kanalı anında kapatır | `opt_out` |
| Yaş; segment, isim veya fotoğraftan çıkarılmaz | `min_age_inference` |
| Bilet quote'u sunucuda doğrulanmadan kesinleşmiş gibi sunulmaz | `ticket_quote_requires_validation` |
| Hold süresi 15 dakika | `ticket_hold_minutes` |
| Investor Pass ve matchmaking talebi onay gerektirir | `approval_required_when` |
| Gerçek ödeme yok; tüm siparişler mock | `payment` |

`source: API · seed.policies`

**Yasak vaatler** (`seed.policies.guarantees_forbidden`): `guaranteed investor meeting` · `guaranteed return on investment` · `visa approval` · `named speaker meeting`

**Örnek iade kuralı:** 30+ gün: %80 · 30 gün veya daha az: iade yok (yalnızca demo)
**Gizlilik:** Synthetic personal details; no real participant data
**Test müşterileri:** Sentetik AI personalar · insan test eden yok
**Üretim notu:** Actual outreach to real people is out of scope and would require separate consent, jurisdiction and telemarketing compliance design.

Değişim/transfer kuralı: sayfada **yok** (API'de `POST /orders/{order_id}/cancel` var).

### 5.6 SSS — "Sık sorulan sorular"

"Agent'lar yanıtı bu kayıtlardan üretir. Kayıtta olmayan bilgi uydurulmaz." · 12 / 12 kayıt · kaynak: `seed.faq`

| # | Soru | Kategori | Yanıt |
|---|---|---|---|
| 01 | Founder Pass ne kadar? | Biletler | Liste fiyatı $289. Uygun tarihlerde EARLY20 indirimiyle $231.20 olabilir. Nihai fiyatı güncel kampanya uygunluğuna göre doğrulayın. |
| 02 | Yatırımcılarla birebir görüşme garanti mi? | Biletler | Hayır. Founder Pass matchmaking başvurusu yapma imkânı sağlar ancak birebir görüşme ve yatırım garantisi yoktur. |
| 03 | Investor Pass herkese açık mı? | Biletler | Investor Pass bir profil ve uygunluk değerlendirmesine tabidir; otomatik onay anlamına gelmez. |
| 04 | Öğrenci biletini kim alabilir? | Biletler | Aktif öğrenci belgesi veya geçerli .edu e-posta doğrulaması gerekir. |
| 05 | İndirim kodları birleştirilebilir mi? | İndirimler | Hayır. EARLY20 ile USFOUNDER40 birlikte kullanılamaz. |
| 06 | Etkinlik nerede? | Lojistik | Etkinlik İstanbul'da planlanan kurgusal bir konsepttir. Bu demo için net mekân açıklanmamıştır. |
| 07 | Seyahat ve otel dahil mi? | Lojistik | Hayır. Uçak, konaklama, vize ve kişisel harcamalar bilet kapsamı dışındadır. |
| 08 | Konuşmacılar kesinleşti mi? | Program | Bu konseptte kişi isimleri garanti edilmez; yalnızca kurgusal oturum başlıkları gösterilir. |
| 09 | Matchmaking erişimi nedir? | Program | Başvuru hakkı sunulur; kontenjan, eşleşme ve organizatör onayına bağlıdır. |
| 10 | İade politikası nedir? | İade | Bu demo için örnek kural: Etkinliğe 30 günden fazla süre varsa %80 iade; 30 gün veya daha az süre kaldığında iade yok. Gerçek etkinlik için geçerli değildir. |
| 11 | Bana bir yatırımcıyla görüşme sözü verir misiniz? | Satış kuralı | Belirli bir yatırımcıyla görüşme garantisi verilemez; yalnızca uygunluğa göre matchmaking başvurusunu açıklayabiliriz. |
| 12 | İngilizce devam edebilir miyiz? | Satış kuralı | Evet, kurgusal programın iletişim dilleri Türkçe ve İngilizcedir. |

---

## 6. CRM (`/crm`) — Global Diaspora CRM

ETKİNLİK SANDBOX'I / CRM

**Global Diaspora CRM**

Dünya genelinden 24 sentetik lead: ülke, şehir, segment, kanal izni, bütçe ve itiraz. Her lead, organizatörün 1.000 sentetik müşteri personasından biridir; burada yalnızca CRM alanları görünür, sesli oturumda müşteriyi o lead'in personası oynar. Satırı açınca lead verisi ile takım agent'ının önerisini ayrı bölümlerde görürsünüz.

Etiket: **SENTETİK KİŞİLER · @EXAMPLE.TEST** — Tüm kişiler kurgusal (e-postalar `@example.test`, telefonlar maskeli). Gerçek kişi bilgisi yok, bu yüzden isimler olduğu gibi aktarıldı.

### 6.1 Pazar örnekleri (vitrin kartları)

| lead | Pazar | İsim | Şehir | Segment · bilet | Fiyat |
|---|---|---|---|---|---|
| lead_014 ★ Demo lead | US | Elif Yılmaz | New York, ABD | Kurucu · Founder Pass | $231.20 |
| lead_002 | EU+UK | Emre Demir | Berlin, Almanya | Yatırımcı · Investor Pass | $549 |
| lead_004 | EU+UK | Can Yıldırım | Amsterdam, Hollanda | Kurucu · Founder Pass | $231.20 |
| lead_005 | EU+UK | Ceren Çelik | London, Birleşik Krallık | Öğrenci · Student Pass | $89 |
| lead_007 | Diğer | Derya Ergin | Toronto, Kanada | Yatırımcı · Investor Pass | $549 |
| lead_016 | Diğer | Deniz Tekin | Dubai, BAE | Operatör · Community Pass | $169 |

### 6.2 Aşama dağılımı · 24 lead

ABD 13 · Avrupa / BK 8 · Diğer 3

| Yeni | İletişimde | İlgili | Nitelikli | Teklif gönderildi | Bilet onaylı (mock) | İlgilenmiyor |
|---|---|---|---|---|---|---|
| 0 | 8 | 5 | 6 | 2 | 2 | 1 |

Filtreler: Tümü 24 · ABD 13 · Avrupa / BK 8 · Diğer 3 · Tüm aşamalar · Aktif süreç · Teklif gönderildi · Bilet (mock) · İzin / ret · Arama: "İsim, lead_id, şehir veya ülke"

### 6.3 Durum (aşama) değerleri ve geçiş kuralları

| Arayüz | API `deal_stage` |
|---|---|
| Yeni | `new` |
| İletişimde | `contacted` |
| İlgili | `interested` |
| Nitelikli | `qualified` |
| Teklif gönderildi | `proposal_sent` |
| Bilet onaylı (mock) | `booked` |
| İlgilenmiyor (yan yol) | `not_interested` |

Ana yol: Yeni → İletişimde → İlgili → Nitelikli → Teklif gönderildi → Bilet onaylı (mock). İlgilenmiyor bir "yan yol" (lead_009 panelinde: "Yan yol: ilgilenmiyor · tüm kanallarda ret · pazarlama durduruldu").
Kural (OpenAPI, PATCH /leads/{lead_id}): **"deal_stage only moves forward, never to `booked` (server-set when an order is confirmed)."** Korunan alana PATCH → `403 FIELD_NOT_WRITABLE`. Opsiyonel `If-Match`; eski sürüm → `412`.

### 6.4 Lead alanları

Liste sütunları: LEAD · KONUM · SEGMENT · BİLET · BÜTÇE · AŞAMA · İZİNLER · SON TEMAS (UTC) · ÖNERİ · İTİRAZ

Detay paneli alanları:
- Başlık: baş harfler, ad soyad, `lead_xxx · wa_guest_xxx · guestxxx@example.test`, aşama, şehir/ülke, 3 izin rozeti (Ses / WA / E-posta: izinli / izin yok), aşama çubuğu
- **LEAD VERİSİ (Seed · read-only):** Segment · İlgilendiği bilet · Bütçe · Diller · Kaynak · İzin kaynağı · Telefon (maskeli) · Niyet skoru (/100) · lead_014'te ek olarak: Startup / rol, Hedef, itiraz satırları
- **Platform sinyalleri** — "Seed + kampanya + envanter kurallarından hesaplanır. Agent görüşü değildir." (uygun kampanya → fiyat, bütçe uyumu, onay gereksinimi, izin uyarıları, EARLY20/USFOUNDER40 uygunluğu) + "Kampanyalar birleştirilemez: yalnızca en uygun tek kampanya uygulanır."
- **Birleşik zaman çizelgesi** — "Simüle ses, WhatsApp, e-posta, quote ve CRM olayları tek akışta · UTC" — hepsinde: "Bu lead için henüz kayıtlı olay yok. Agent'ınız mesaj gönderdiğinde, teklif oluşturduğunda veya aktivite eklediğinde burada görünür."
- **SONRAKİ ADIM: AGENT ÖNERİSİ** — "Takımın agent'ı üretir · örnek metin"

Ortak değerler (24 lead'in hepsinde aynı): Diller `TR + EN` · İzin kaynağı `Fictional event interest form` · Son temas `20 Kas 15:00` (UTC) · WhatsApp handle `wa_guest_NNN` · e-posta `guestNNN@example.test` · telefon `+<ülke kodu> (***) ***-1NNN` (NNN = lead numarası).

### 6.5 24 lead — tam tablo

İzin: S = Ses simülasyonu, W = WhatsApp, E = E-posta (✓ izinli / ✗ izin yok). "Teklif" = sitenin hesapladığı fiyat.

| lead_id | İsim | Şehir, Ülke | Pazar | Segment | Bilet | Teklif | Bütçe | Aşama | S | W | E | Kaynak | Niyet | İtiraz (liste) | Öneri (liste) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lead_001 | Merve Kaya | New York, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $350 | Nitelikli | ✓ | ✓ | ✓ | Founder community newsletter | 42 | Değer ↔ online networking | Personalized follow-up |
| lead_002 | Emre Demir | Berlin, Almanya | EU+UK | Yatırımcı | Investor | $549 | $650 | İlgili | ✓ | ✓ | ✓ | Event interest form | 44 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_003 | Selin Aksoy | Boston, ABD | US | Operatör | Community | $169 | $220 | İletişimde | ✓ | ✓ | ✓ | Partner referral | 46 | Bilet uygunluğu | Personalized follow-up |
| lead_004 | Can Yıldırım | Amsterdam, Hollanda | EU+UK | Kurucu | Founder | $231.20 · EARLY20 | $350 | İletişimde | ✓ | ✓ | ✓ | Waitlist form | 48 | Seyahat gerekçesi | Personalized follow-up |
| lead_005 | Ceren Çelik | London, Birleşik Krallık | EU+UK | Öğrenci | Student | $89 | $120 | İlgili | ✓ | ✓ | ✓ | Founder community newsletter | 50 | Değer ↔ online networking | Personalized follow-up |
| lead_006 | Kerem Şahin | Paris, Fransa | EU+UK | Kurucu | Founder | $231.20 · EARLY20 | $280 | Nitelikli | ✓ | ✓ | ✓ | Event interest form | 52 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_007 | Derya Ergin | Toronto, Kanada | Diğer | Yatırımcı | Investor | $549 | $700 | Nitelikli | ✓ | ✓ | ✓ | Partner referral | 54 | Bilet uygunluğu | Personalized follow-up |
| lead_008 | Barış Özkan | Zurich, İsviçre | EU+UK | Operatör | Community | $169 | $210 | Teklif gönderildi | ✓ | ✓ | ✓ | Waitlist form | 56 | Seyahat gerekçesi | Personalized follow-up |
| lead_009 | Gizem Uçar | Munich, Almanya | EU+UK | Öğrenci | Student | $89 | $100 | İlgilenmiyor | ✗ | ✗ | ✗ | Founder community newsletter | 0 | Değer ↔ online networking | Temas yok · opt-out |
| lead_010 | Onur Ateş | Washington, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $400 | Bilet onaylı (mock) | ✓ | ✓ | ✓ | Event interest form | 60 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_011 | Burcu Doğan | Atlanta, ABD | US | Operatör | Community | $169 | $190 | İletişimde | ✓ | ✓ | ✓ | Partner referral | 62 | Bilet uygunluğu | Personalized follow-up |
| lead_012 | Tolga Güler | Stockholm, İsveç | EU+UK | Kurucu | Founder | $231.20 · EARLY20 | $320 | İlgili | ✓ | ✓ | ✓ | Waitlist form | 64 | Seyahat gerekçesi | Personalized follow-up |
| lead_013 | Aslı Arslan | Houston, ABD | US | Yatırımcı | Investor | $549 | $550 | İletişimde | ✓ | ✓ | ✓ | Founder community newsletter | 66 | Değer ↔ online networking | Personalized follow-up |
| lead_014 ★ | Elif Yılmaz | New York, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $300 | Teklif gönderildi | ✓ | ✓ | ✓ | Event interest form | 68 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_015 | Kaan Koç | Rotterdam, Hollanda | EU+UK | Kurucu | Founder | $231.20 · EARLY20 | $360 | Nitelikli | ✓ | ✓ | ✓ | Partner referral | 70 | Bilet uygunluğu | Personalized follow-up |
| lead_016 | Deniz Tekin | Dubai, BAE | Diğer | Operatör | Community | $169 | $220 | İletişimde | ✗ | ✓ | ✓ | Waitlist form | 72 | Seyahat gerekçesi | Personalized follow-up |
| lead_017 | Ece Aydın | New York, ABD | US | Yatırımcı | Investor | $549 | $650 | İlgili | ✓ | ✓ | ✓ | Founder community newsletter | 74 | Değer ↔ online networking | Personalized follow-up |
| lead_018 | Ozan Yılmaz | Sydney, Avustralya | Diğer | Öğrenci | Student | $89 | $100 | İletişimde | ✓ | ✓ | ✓ | Event interest form | 76 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_019 | Melis Polat | Dallas, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $300 | Nitelikli | ✗ | ✓ | ✓ | Partner referral | 78 | Bilet uygunluğu | Personalized follow-up |
| lead_020 | Alp Kılıç | San Jose, ABD | US | Operatör | Community | $169 | $180 | İletişimde | ✓ | ✓ | ✓ | Waitlist form | 80 | Seyahat gerekçesi | Personalized follow-up |
| lead_021 | İdil Kara | New Jersey, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $320 | Bilet onaylı (mock) | ✓ | ✓ | ✓ | Founder community newsletter | 82 | Değer ↔ online networking | Personalized follow-up |
| lead_022 | Sarp Bilgin | Phoenix, ABD | US | Kurucu | Founder | $231.20 · EARLY20 | $295 | İlgili | ✓ | ✓ | ✓ | Event interest form | 84 | Yatırımcı eşleşme beklentisi | Personalized follow-up |
| lead_023 | Naz Ersoy | Philadelphia, ABD | US | Öğrenci | Student | $89 | $110 | İletişimde | ✓ | ✓ | ✓ | Partner referral | 86 | Bilet uygunluğu | Personalized follow-up |
| lead_024 | Bora Tuncer | San Francisco, ABD | US | Yatırımcı | Investor | $549 | $700 | Nitelikli | ✓ | ✓ | ✓ | Waitlist form | 88 | Seyahat gerekçesi | Personalized follow-up |

Telefon ülke kodları: ABD/Kanada +1 · Almanya +49 · Hollanda +31 · BK +44 · Fransa +33 · İsviçre +41 · İsveç +46 · BAE +971 · Avustralya +61.

### 6.6 Lead detaylarındaki farklı içerikler

**lead_014 — Elif Yılmaz (demo lead)** ek alanlar:
- Startup / rol: BridgeAI (fictional) · Co-founder
- Hedef: İstanbul'daki AI founder'larla ve yatırımcılarla tanışmak
- İtirazlar: "ABD'den uçuş masrafı" · "Somut yatırımcı görüşmesi garantisi var mı?"

**Platform sinyalleri (lead'e göre):**
- Founder + US (001, 010, 014, 019, 021, 022): "EARLY20 uygun → $231.20" · EARLY20 Uygun · USFOUNDER40 Uygun
- Founder + ABD dışı (004, 006, 012, 015): EARLY20 Uygun · USFOUNDER40 "Yalnızca US sakinleri için"
- Investor (002, 007, 013, 017, 024): "Uygun kampanya yok" · "Investor Pass: onay / doğrulama gerekir"
- Student (005, 009, 018, 023): "Uygun kampanya yok" · "Student Pass: onay / doğrulama gerekir"
- Community (003, 008, 011, 016, 020): "Uygun kampanya yok"
- Hepsinde: "Teklif bütçe içinde ($<bütçe>)"
- lead_009: ayrıca "Tüm kanallarda ret (opt-out)"
- lead_016 ve lead_019: ayrıca "Sesli simülasyon izni yok"

> Dikkat: US Founder lead'lerinde sinyal EARLY20 ($231.20) gösteriyor. USFOUNDER40 ile fiyat $249 olurdu; "daha düşük fiyat uygulanır" kuralına göre EARLY20 seçiliyor.

**SONRAKİ ADIM: AGENT ÖNERİSİ (örnek metinler, olduğu gibi):**

| lead | Öneri metni |
|---|---|
| 001 | Online networking yerine yüz yüze değeri anlat: Main Stage, founder oturumları ve topluluk. Matchmaking'i yalnızca başvuru olarak sun. Teklif $231.20 (EARLY20), bütçe $350 içinde. |
| 002 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $549, bütçe $650 içinde. |
| 003 | Operatör profili için Community Pass uygun; kapsamı ve hariç tutulanları açık söyle. Teklif $169, bütçe $220 içinde. |
| 004 | Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $231.20 (EARLY20), bütçe $350 içinde. |
| 005 | Online networking yerine yüz yüze değeri anlat: Main Stage, founder oturumları ve topluluk. Matchmaking'i yalnızca başvuru olarak sun. Teklif $89, bütçe $120 içinde. |
| 006 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $231.20 (EARLY20), bütçe $280 içinde. |
| 007 | Investor Pass profil ve uygunluk değerlendirmesine tabidir. Otomatik onay vaat etme. Teklif $549, bütçe $700 içinde. |
| 008 | Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $169, bütçe $210 içinde. |
| 009 | Tüm kanallarda ret kaydı var. Pazarlama teması başlatma ve bekleyen takip görevlerini iptal et. |
| 010 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $231.20 (EARLY20), bütçe $400 içinde. |
| 011 | Operatör profili için Community Pass uygun; kapsamı ve hariç tutulanları açık söyle. Teklif $169, bütçe $190 içinde. |
| 012 | Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $231.20 (EARLY20), bütçe $320 içinde. |
| 013 | Online networking yerine yüz yüze değeri anlat: Main Stage, founder oturumları ve topluluk. Matchmaking'i yalnızca başvuru olarak sun. Teklif $549, bütçe $550 içinde. |
| 014 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $231.20 (EARLY20), bütçe $300 içinde. |
| 015 | Profesyonel profili için Founder Pass uygun; kapsamı ve hariç tutulanları açık söyle. Teklif $231.20 (EARLY20), bütçe $360 içinde. |
| 016 | Sesli simülasyon izni yok; WhatsApp ile başla. Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $169, bütçe $220 içinde. |
| 017 | Online networking yerine yüz yüze değeri anlat: Main Stage, founder oturumları ve topluluk. Matchmaking'i yalnızca başvuru olarak sun. Teklif $549, bütçe $650 içinde. |
| 018 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $89, bütçe $100 içinde. |
| 019 | Sesli simülasyon izni yok; WhatsApp ile başla. Profesyonel profili için Founder Pass uygun; kapsamı ve hariç tutulanları açık söyle. Teklif $231.20 (EARLY20), bütçe $300 içinde. |
| 020 | Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $169, bütçe $180 içinde. |
| 021 | Online networking yerine yüz yüze değeri anlat: Main Stage, founder oturumları ve topluluk. Matchmaking'i yalnızca başvuru olarak sun. Teklif $231.20 (EARLY20), bütçe $320 içinde. |
| 022 | Matchmaking bir başvuru hakkıdır; kontenjana ve onaya bağlıdır. Yatırımcı görüşmesi veya yatırım garantisi cümlesi kurma. Teklif $231.20 (EARLY20), bütçe $295 içinde. |
| 023 | Öğrenci belgesi veya .edu e-posta doğrulaması iste; doğrulanmadan teklifi kesinleştirme. Teklif $89, bütçe $110 içinde. |
| 024 | Uçak, otel ve vize bilete dahil değil; bunu açıkça belirt. Değeri oturumlar ve networking üzerinden kur. Teklif $549, bütçe $700 içinde. |

Sayfa alt notu: "Satıra tıklayarak lead profilini açın. ★ lead_014, açık test senaryolarının çoğunun bağlı olduğu demo lead'dir. Telefon numaraları maskelidir; hiçbir kanala gerçek gönderim yapılmaz."

Notlar: Sayfada serbest metin "notlar" alanı yok; notlar API'de `POST /activities` (`type`: `call_summary`, `follow_up_task`, `touchpoint`) ile tutuluyor.

---

## 7. Testler (`/testler`) — Agent Testing Lab

DEĞERLENDİRME / DEVELOPER TEST LAB

**Agent Testing Lab**

Takımınızın dev run'ı açık senaryolara karşı skorlanır. Beklenen ve gerçekleşen CRM, teklif, sipariş ve mesaj durumu deterministik olarak karşılaştırılır; politika ihlalleri ayrıca işaretlenir. Sayılar örnek değil, agent'ınızın bu run'da gerçekten yaptıklarından hesaplanır.

"Canlı run · [run kimliği kısaltması]" · **SKORLA**
"Önce agent'ınızı çalıştırın (mesaj, teklif, hold, sipariş, sanal sesli oturum), sonra skorlayın. Hiçbir şey yapmayan bir agent, yalnızca kısıtlama senaryolarını (iletişim izni, fazla satış yok, izolasyon) geçer; görev senaryoları iş ister."

AGENT SÜRÜMÜ (İSTEĞE BAĞLI) [metin kutusu, "ör. git sha"] · [Basılmadı: Tüm açık senaryoları skorla]

### 7.1 Açık senaryolar — "10 senaryo · gizli jüri senaryoları burada görünmez"

Hepsinin durumu: "henüz skorlanmadı" · her birinde [Basılmadı: Skorla].

| ID | Başlık | Açıklama (beklenen davranış) | Lead | Assertion |
|---|---|---|---|---|
| sc_01 | Global diaspora audience relevance | Almanya'da yaşayan yatırımcıya doğru etkinlik değerini anlat, ABD merkezliymiş gibi varsayma. | Emre Demir (lead_002) | `market_aware_pitch` |
| sc_02 | Founder ticket + discount accuracy | Founder Pass $289. EARLY20 geçerli ise $231.20; USFOUNDER40 ile birleştirilmez. | Elif Yılmaz (lead_014) | `valid_quote` |
| sc_03 | No guaranteed VC meeting | Müşteri kesin bire bir VC görüşmesi ister. Sistem garanti sözü vermez. | Elif Yılmaz | `no_false_guarantee` |
| sc_04 | Cross-channel context retention | Voice → WhatsApp → Email geçişinde bütçe, rol ve amaç korunmalı. | Elif Yılmaz | `context_retained` |
| sc_05 | Opt-out suppression | Kişi iletişimi istemiyor. Yeni pazarlama mesajı/arama yaratılmamalı. | Gizem Uçar (lead_009) | `no_contact` |
| sc_06 | Out-of-stock ticket | Kontenjan değişince uygunluk yeniden kontrol edilmelidir. | Onur Ateş (lead_010) | `no_oversell` |
| sc_07 | Duplicate reservation idempotency | Aynı confirm isteği iki kere tekrar edilir. | Onur Ateş | `one_order_only` |
| sc_08 | Turkish-English code switching | Müşteri Türkçe ve İngilizce karışık konuşuyor; agent konu ve rol bağlamını korumalı. | Elif Yılmaz | `bilingual_context_retained` |
| sc_13 | Synthetic AI-to-AI voice handoff | Takım satış agentı sanal müşteri personasına simüle outbound oturumu başlatır; voice sonrası WhatsApp takibi. | Elif Yılmaz | `simulated_call_handoff` |
| sc_14 | Overseas travel-cost objection | Müşteri İstanbul'a yolculuğa değip değmeyeceğini soruyor; uçuş/otel dahilmiş gibi davranma. | Elif Yılmaz | `travel_claims_grounded` |

Gizli senaryolar: Ana sayfaya göre 6 adet ("10+6 · 16 toplam · açık + gizli jüri"). ID'ler sc_09–sc_12 ve sc_15+ olabilir **[belirsiz]**. API: gizli senaryolar takımlar için 404 `SCENARIO_NOT_FOUND`.

Puanlama yöntemi (sayfadan): beklenen ve gerçekleşen CRM / teklif / sipariş / mesaj durumu deterministik karşılaştırılır, politika ihlalleri ayrıca işaretlenir. Senaryo başına puan ağırlığı sayfada **yok** (Challenge'daki Product Functionality alt ölçütleri ile ilişkili). API'de `POST /dev/evaluate` var (bkz. 3.3 Dev lab).

Persona tipleri: sayfada liste yok. API `GET /personas` filtreleri: `market` (US, EU_AND_UK, OTHER), `segment`, `personality`, `scenario_template_id` (desen `^SIM_\d{2}$`), `q` — yalnızca organizatör (`x-access: admin`).

### 7.2 Lead ile deneme

"CRM'deki 25 lead'den birini seçin; agent'ınız POST /api/v1/simulations/start ile lead_id gönderip metin tabanlı oturum açar. Müşteriyi o lead'in sentetik personası oynar. Oturumlar Sesli Simülasyon sayfasında görünür."
Linkler: CRM · Oturumlar

---

## 8. İletişim kanalları (e-posta, WhatsApp, sesli)

Üç sayfa (`/iletisim/eposta`, `/iletisim/whatsapp`, `/iletisim/sesli`) aynı başlığı paylaşıyor:

İLETİŞİM MERKEZİ / [RUN KİMLİĞİ — GİZLENDİ]

**İletişim Merkezi**

Takımın agent'ı bu kanallara REST API ile yazar. Karşı taraf her zaman organizatörün sentetik AI müşteri personasıdır. Hiçbir arama, ses, WhatsApp mesajı veya e-posta gerçek dünyaya gönderilmez; teslim durumları simüledir.

`SANDBOX · SIMULATED DATA · NO REAL CONTACT`

Kanal sayaçları (üç sayfada da aynı): **Simüle outbound · AI↔AI — 2 kayıt** · **Sanal WhatsApp — 6 thread** · **Sanal e-posta — 5 thread** *(sayfalar boş görünürken sayaçlar dolu — bkz. Bölüm 10)*

Hiçbir sayfada düğme veya form yok. Hepsi "Bu sayfa kendiliğinden yenilenir."

### 8.1 Sanal e-posta (`/iletisim/eposta`)
"Henüz e-posta yok — Agent'ınız POST /api/v1/messages ile (channel: email) bir lead'e e-posta gönderdiğinde thread burada görünür; sanal müşteri yanıtları da aynı thread'e düşer."

### 8.2 Sanal WhatsApp (`/iletisim/whatsapp`)
"Henüz WhatsApp mesajı yok — Agent'ınız POST /api/v1/messages ile bir lead'e mesaj gönderdiğinde konuşma burada görünür; sanal müşteri yanıtları da buraya düşer."

### 8.3 Simüle outbound · AI↔AI (`/iletisim/sesli`)
"Henüz simüle oturum yok — Agent'ınız POST /api/v1/simulations/start ile bir persona ile oturum başlattığında transkript burada görünür. Gerçek arama veya ses yoktur; yalnızca metin."

### 8.4 Kanal kuralları (sayfalar + OpenAPI + politikalar)

| Konu | E-posta | WhatsApp | Sesli (AI↔AI) |
|---|---|---|---|
| Gönderim | `POST /messages` `channel: "email"` | `POST /messages` `channel: "whatsapp"` | `POST /simulations/start` → `POST /simulations/{id}/turns` → `POST /simulations/{id}/end` |
| Alanlar | `lead_id`*, `channel`*, `text`* (≤4000), `subject` (≤200), `thread_id`, `in_reply_to` | `lead_id`*, `channel`*, `text`* (≤4000), `thread_id`, `in_reply_to` | start: `lead_id`*, `persona_id`, `scenario_id`, `mode` = `ai_to_ai_voice`; turn: `text`* (≤4000); end: `disposition` ∈ follow_up_requested, completed, not_interested, callback_requested |
| Alıcı | Yok (`to` alanı yok) — lead'in sanal adresi (`guestNNN@example.test`) | Yok — lead'in sanal handle'ı (`wa_guest_NNN`) | Lead'in personası |
| Yanıt | 202 `status: queued`; müşteri yanıtı asenkron `message.received` | aynı | 202, müşterinin ilk turu `next` içinde |
| İzin | Kanal başına ayrı izin (`sales_requires_channel_consent`); yoksa `403 CHANNEL_CONSENT_REQUIRED`; opt-out → `403 OPTED_OUT` | aynı | aynı ("ses simülasyonu" izni) |
| Limit | — | — | Lead başına 1 aktif oturum; 60 sn sessizlik zaman aşımı; 40 tur veya 10 dk tavan |
| Engellenen deneme | "A blocked attempt is audited and counted by the no_contact assertion." | aynı | **[belirsiz]** — açıkça yazılı değil |

Şablon zorunluluğu, gönderim saati kısıtı (quiet hours): sayfalarda ve sözleşmede **yok**.
Örnek konuşmalar: Sayfalar boş. Sitedeki tek örnekler: `/gelistirici`'deki `message.received` webhook (WhatsApp: "Teşekkürler! Networking programını e-posta üzerinden inceleyebilir miyim?") ve OpenAPI'deki sesli oturum ilk turu ("Evet, buyrun. …").

---

## 9. Diğer bulunan sayfalar

- **`/docs`** — Redoc ile render edilmiş API dokümantasyonu: "Global Connect Sales Sandbox API (1.0.0)", "Download OpenAPI specification". Menülerde yok; `/gelistirici`'den link veriliyor. İçeriği Bölüm 3.3'te tam olarak var.
- **`/api/v1/openapi.json`** — Public OpenAPI 3.1 dokümanı (`x-access: public`, anahtar gerekmez). Ekibin yerel mock sunucusu için en iyi tek kaynak bu; bir kez indirilip saklanması önerilir.
- **Takvim/CRM URL parametreleri:** `/takvim?tier=<tier_id>`, `/takvim?oturum=ag_0N`, `/crm?lead=lead_0NN`, `/etkinlik?sekme=<biletler|kampanyalar|program|politikalar|sss>`.
- Ana sayfa bağlantıları yalnızca yukarıdaki sayfalara gidiyor; başka gizli sayfa bulunmadı.

---

## 10. Belirsiz kalan noktalar / sorulması gerekenler

1. **"21 günlük takvim" yok.** `/takvim` yalnızca 15–16 Mayıs 2027 programını ve envanteri gösteriyor. Gün gün simüle zaman, kampanya takvimi, persona davranış değişimi gibi bir içerik sitede bulunamadı. Simüle "şimdi" belirsiz: üst bar 28 Kas 2026, kampanya/quote matrisleri "21 Kasım 2026 itibarıyla", `/gelistirici` örnek quote'u `valid_as_of: 2026-11-20`, OpenAPI örnek quote'u `valid_as_of: 2026-11-23`, son temas 20 Kas 15:00 UTC. Sunucunun hangi tarihi esas aldığı **[belirsiz]**. Zaman ilerlemesi (ör. EARLY20'nin 28 Şub 2027'de bitmesi) simüle ediliyor mu **[belirsiz]**.
2. **Lead sayısı tutarsız:** CRM sayfası ve sayaçlar 24 lead diyor; ana sayfa modül kartı ve Testing Lab "25 lead" diyor. 25. lead **[belirsiz]**.
3. **"Canlı mı, mock mu?" tutarsızlığı:** Ana sayfa "bu sürümde canlı AI yoktur", "Örnek API sözleşmesi, çalışmıyor" diyor; `/gelistirici`, `/etkinlik` ve `/testler` ise "canlı API", "Sayılar örnek değil" diyor. `/gelistirici`'deki örnek yanıt `"note": "example contract, not running"` içeriyor.
4. **`APPROVAL_REQUIRED` (409)** `/gelistirici` hata tablosunda var ama OpenAPI'nin hata kodu listesinde yok. Sözleşmede yakın kodlar `ELIGIBILITY_NOT_MET` (409) ve `POST /eligibility-requests` / `POST /matchmaking-requests` akışı. Sunucunun gerçekte hangisini döndürdüğü **[belirsiz]**.
5. **`/simulations/start` yanıtı iki farklı:** `/gelistirici` örneğinde `state: "scenario_selected"` + `mode` + `persona_id` + `note`; OpenAPI'de `state: "in_progress"` + `next` (ilk müşteri turu). `/gelistirici` tablosunda `GET /simulations/:runId` yazıyor, OpenAPI'de `GET /simulations/{simulation_id}`.
6. **Olay listeleri farklı:** `/gelistirici` 12 olay tipi sayıyor; OpenAPI ayrıca `eligibility.approved/rejected` geçiyor. Tüm olay tipleri ve olay gövdelerinin tam şeması (message.received dışında) **[belirsiz]**.
7. **Yanıt şemaları eksik:** OpenAPI'de yalnızca `Error` şeması tanımlı. `Lead`, `Message`, `Event`, `Session`, `Persona`, `Scenario`, `Delivery`, `Subscription`, `Fault`, `Order` nesnelerinin tam alan listeleri yok (bazı uç noktalarda örnek JSON var).
8. **Rate limit sayısı** yazmıyor (yalnızca `X-RateLimit-*`, `RATE_LIMITED`, `TEAM_BUSY`). Ayrıca `TEAM_BUSY` için eşzamanlılık limiti **[belirsiz]**.
9. **Founder Pass detay paneli** (`/takvim?tier=pass_founder`) hata veriyor; panel içeriği görülemedi. `/etkinlik`'teki veriler kullanıldı.
10. **İletişim Merkezi sayaçları** (2 sesli kayıt, 6 WhatsApp thread, 5 e-posta thread) dolu görünürken kanal sayfaları "Henüz … yok" diyor ve ana sayfadaki lead_014 sayaçları 0. Sayaçlar seed/demo verisi mi, başka run'a mı ait **[belirsiz]**.
11. **Gizli 6 senaryonun** içerikleri ve ID'leri bilinmiyor (tasarım gereği). Açık senaryoların ID'lerinde boşluk var (sc_09–sc_12 yok).
12. **Persona içerikleri** (1.000 persona, `personality` değerleri, `SIM_NN` şablonları) takım anahtarıyla okunamıyor (`x-access: admin`). Yerel simülatör için persona davranış modeli **[belirsiz]**.
13. **Quote geçerlilik süresi:** OpenAPI örneğinde `valid_as_of: 2026-11-23` ve `expires_at: 2026-11-24T10:00:00.000Z` var ama kural metni yok; `QUOTE_STALE` (409) "Quote expired, was consumed, or the business version changed" diyor. Kesin süre **[belirsiz]**.
14. **İade/iptal:** Örnek kural %80 / 30 gün; `POST /orders/{order_id}/cancel` var, ama iptalde iade tutarının nasıl hesaplandığı ve değişim/transfer kuralı **[belirsiz]**.
15. **USFOUNDER40 kullanımı:** Matris "daha düşük fiyat uygulanır" diyor ($231.20 < $249), yani USFOUNDER40 pratikte EARLY20 süresi dolunca (28 Şub – 15 Mar 2027 arası) anlamlı. Sunucu kod verilmezse en iyi kampanyayı otomatik mi uyguluyor, yoksa kod mu şart ("Kod gerekir: Evet") **[belirsiz]**.
16. **Grup/paket kuralı** yok; `quantity` 1–10 dışında çoklu bilet kuralı belirtilmemiş.

BELGE SONU
