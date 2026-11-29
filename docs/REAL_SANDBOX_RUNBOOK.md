# Gerçek Sandbox: güvenli ilk deneme

Bu belge yalnız organizatörün **sentetik** Global Connect sandbox'ı içindir.
Gerçek iletişim sağlayıcısı, gerçek telefon numarası veya gerçek müşteri yoktur.

## 1. Anahtarı güvenli tutun

Bearer anahtarı paroladır. Sohbette, ekran görüntüsünde, Git'te veya `.env` dosyasında
paylaşılmış bir anahtarı Developer Workspace'ten iptal edin ve yenisini üretin. Yeni
anahtarı yalnız yerel panelin parola alanına ya da geçici terminal oturumuna girin.

## 2. Önce yazmasız bağlantı kontrolü

```sh
cd /home/koesan/Müzik/heckathon/global-connect-agent
.venv/bin/python -m webui.app
```

Tarayıcıda `http://127.0.0.1:8090` → **Ayarlar** açın. Yayımlanan adres
`https://hackathon.girisimciler.co/api/v1` olarak kalmalı. Yeni `sbx_team_...`
anahtarını girip **Anahtarı belleğe al** ve ardından **Salt-okunur kontrol** düğmesine
basın.

Başarılı kontrolde yalnız bunlar `200` döner:

- `GET /event`
- `GET /tickets`
- `GET /campaigns`

Bu adım mesaj, quote, hold, sipariş, CRM değişikliği veya simülasyon oluşturmaz. Anahtar
panel süreci kapanınca bellekten silinir ve hiçbir yanıt/rapora yazılmaz.

## 3. Panelden tek, canlı AI↔AI smoke oturumu

**Canlı Demo → Gerçek sandbox AI↔AI** ekranını açın. Panel yalnız takımın erişebildiği
lead listesini ve organizatörün yayımladığı açık senaryoları okur; gizli persona verisini
göstermez veya kullanmaz.

1. Bir izinli lead seçin.
2. O lead için yayımlanmış bir açık senaryo varsa seçin. Panel senaryo başka bir lead'e
   aitse seçimi engeller.
3. Her izinli lead için kullanılabilen **Serbest AI↔AI smoke testi** ile senaryosuz tek
   görüşme de başlatılabilir.
4. Başlatma onayından sonra ajan yerel LLM ile konuşur; müşteri yanıtları sandbox'tan
   gelir. Sesli transkript, sunucu quote'u ve e-posta/WhatsApp takip mesajları panelde
   görünür. Yeni sentetik e-posta/WhatsApp yanıtları aynı ajan bağlamına geri verilir.
   Yanıtın gecikmesi **tamamlandı** anlamına gelmez: oturum `Yanıt bekleniyor` durumunda
   açık kalır ve yalnız operatör **Oturumu durdur** düğmesine basarsa bekleme biter.
   Normal akış, lead'in izinli e-posta/WhatsApp tercihinden başlar; sesli simülasyon
   yalnız açık `sc_13` ses devri senaryosunda ilk kanal olarak kullanılır.

Başlat düğmesi `POST /simulations/start` ile gerçek sandbox run'ına kayıt oluşturabilir;
konuşmanın sonucuna göre CRM, quote veya izinli mesaj olayları da oluşabilir. İlk testte
tek lead ve tek oturumla kalın.

### Lead geçmişi, toplu ilk temas ve takip

- **Bu lead'in geçmişini yükle**, `GET /messages?lead_id=…` ve birleşik
  `GET /leads/{lead_id}/timeline` ile sandbox'taki konuşma/CRM/quote/hold/sipariş
  geçmişini ve sunucunun satış durumunu gösterir. `confirmed_mock`/`confirmed`
  siparişi olan lead yeniden başlatılamaz: bu, ikinci kez satış denemesi yerine
  geçmişteki sonucu koruyan bilinçli bir güvenlik kapısıdır. Lead değiştirip
  istediğiniz önceki konuşmaya dönebilirsiniz.
- Resmî senaryolar yalnız organizatörün ilişkilendirdiği lead'lerde görünür. Her izinli
  lead için **Serbest AI↔AI smoke testi** vardır; senaryosu olmayan lead'le de konuşma
  yapılabilir.
- **Toplu ilk temas** en fazla 10 lead için, açık kullanıcı onayıyla ve seri çalışır.
  Her mesaj yerel LLM tarafından lead bağlamına göre hazırlanır. Mevcut mesaj geçmişi
  olan lead atlanır; böylece toplu işlem mevcut konuşmayı ikinci bir ilk mesajla bozmaz.
- Yanıt gelmezse sistem otomatik yeni mesaj bombardımanı yapmaz. Sandbox'a 24 saat
  sonrası için bir `follow_up_task` aktivitesi yazılır. Panel süreci açık kalırsa vade
  geldiğinde önce yeni inbound yanıtı, sipariş ve kanal iznini yeniden kontrol eder;
  yalnızca yanıt yoksa diğer izinli yazılı kanalda tek, nazik ve satış kapatmayan takip
  gönderir. En fazla iki böyle takip vardır. Opt-out, sipariş, red veya kapat düğmesi
  tüm otomatik teması hemen keser. Panel yeniden başlatılırsa API'deki görev kaydı
  korunur fakat arka planda sessizce mesaj gönderilmez; operatör geçmişi inceleyerek
  yeniden başlatır.
- Bir canlı oturumda hiç müşteri veya ajan mesajı oluşmazsa panel bunu **Temas
  kurulamadı** olarak gösterir; `tamamlandı` veya satış başarısı saymaz. Transkriptte
  kanal izni ya da sandbox HTTP sonucu görünür.

### Siparişin ne zaman satıldığı

Müşterinin “evet” demesi tek başına satış değildir. Sıra şöyledir: sunucu quote'u →
kaydedilmiş müşteri onayı → 15 dakikalık hold → `POST /orders/confirm`. Student ve
Investor Pass `pending_approval` üretebilir; bu durumda gelir sıfırdır. Sadece
`confirmed_mock`/`confirmed` sipariş panelde **Satıldı** ve gerçekleşen gelir olarak
gösterilir. Onaylanan sipariş için tek bir sandbox onay mesajı, doğrulanmış sipariş
referansı ile gönderilir.

### Dev run'ı sıfırlama

Bir lead zaten satın aldıysa bunu yalnız panelden gizlemek doğru değildir; organizer
kaydındaki sipariş korunur ve aynı lead'e ikinci satış engellenir. Baştan denemek için
**Ayarlar → Dev run'ı sıfırla** bölümünde organizer'ın `GET /runs` ile verdiği dev run'ı
seçin, `RESET_SANDBOX_RUN` yazın ve tarayıcı onayını verin. Bu işlem
`POST /runs/{run_id}/reset` çağrısıdır: lead'ler, mesajlar, teklifler, hold'lar,
siparişler, oturumlar, envanter ve olay geçmişi seed durumuna döner. Geri alınamaz;
anahtarlar ve kayıtlı webhook'lar korunur. Açık canlı oturum veya toplu gönderim varken
sıfırlama bilinçli olarak engellenir.

## 4. Komut satırından tek, adlandırılmış AI↔AI smoke oturumu

Yalnız bağlantı kontrolü yeşil olduktan ve ekip gerçek sandbox kaydı oluşturmayı
onayladıktan sonra tek açık senaryoyu çalıştırın. Terminalde anahtarı görünmez okuyun:

```sh
read -rs SANDBOX_TOKEN; export SANDBOX_TOKEN; echo
export SANDBOX_API_BASE_URL='https://hackathon.girisimciler.co/api/v1'
export AGENT_BRAIN=local
export LOCAL_MODEL='hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M'
.venv/bin/python -m agent.main smoke lead_014 --scenario sc_13
unset SANDBOX_TOKEN
```

Bu komut simülasyon, sunucunun izin verdiği takdirde CRM/quote/hold/message kayıtları
oluşturabilir. Bu nedenle önce yalnızca **bir** açık senaryo ile kullanın; tüm lead'leri
işleyen `run` veya `drain` komutlarını ilk canlı denemede çalıştırmayın.

`--persona` yalnız organizatörün açıkça verdiği bir persona kimliği varsa eklenir. Gizli
persona verisini tahmin etmeyin veya kullanmayın.

## 5. Sonucu kontrol edin

Developer Workspace'te Simüle Outbound, Sanal WhatsApp/E-posta ve Değerlendirme
ekranlarını açın. Doğrulanacaklar: doğru kanal izni, sunucu kaynaklı fiyat, açık müşteri
onayı olmadan sipariş olmaması, bir lead için en fazla bir sipariş ve opt-out sonrası
temas olmamasıdır.
