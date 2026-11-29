# Bilinmeyen persona genelleştirme güvenceleri

Yerel `sandbox/scenarios.py` personaları yalnız regresyon testi içindir. Yarışma sandbox'ındaki persona kimlikleri, hikâyeleri, bütçeleri, karar günleri ve gizli değerlendirme koşulları ajana önceden bilinmiyor kabul edilir.

## Çalışma zamanında kullanılan tek veri

- Yayınlanmış CRM alanları: kimlik, dil, şehir/pazar, segment, izinler, tercih edilen kanal, zaman dilimi, mevcut CRM aşaması ve konuşma geçmişi.
- Canlı `/policies` kataloğu ve `/quotes` yanıtı.
- Müşterinin o ana kadar söylediği rol, katılımcı sayısı, gün, itiraz ve zaman tercihi.

## Bilerek kullanılmayan veri

- Yerel persona dosyasındaki gizli hikâye, bütçe eşiği, ideal bilet, karar günü, satın alma isteği ve test beklentisi.
- Belirli `pXX`, lead veya scenario kimliği.
- Sabit kampanya kodu, sabit fiyat, sabit paket içeriği ya da kişisel ödeme günü.

## Genelleştirme mekanizmaları

1. Katalog geldiğinde rol→paket eşlemesi paket kimliğiyle değil ad/açıklama/içerik anahtarlarıyla kurulur. Katalog açıklaması varsa müşteri metninde statik yerel paket açıklaması yerine o açıklama kullanılır.
2. Kampanya kodu sadece quote yanıtındaki `eligible_campaigns` listesinden seçilir; hiç kod dönmezse kampanyasız quote geçerlidir.
3. CRM segmenti kesin gerçek değil başlangıç bağlamıdır. Bilinmiyorsa ajan rol/amaç keşfi yapar; müşteri farklı rol belirtiyorsa konuşma bilgisi önceliklidir.
4. Takip günü müşterinin açıkça söylediği kampanya günüyle alınır. “Haftaya”, maaş, son anda gibi belirsiz ifadeler yalnız kampanya politikasıyla yaklaşık tek takip üretir; ajanın müşteri için sabit bir karar/maaş günü varsaymasına izin verilmez.
5. Model yalnız metin yazar ve bilgi çıkarır. Fiyat, kampanya, kanal izni, sipariş onayı, idempotency ve CRM geçişi deterministik katmandadır.

## Kanıt ve sınır

Yerel testler farklı dil, rol, izin, itiraz, grup ve takip durumlarını kapsar; 1.000-lead kurallı ölçek koşusu ayrı çalışır. Bu, gizli organizatör personalarında kesin skor garantisi değildir. Gerçek sandbox'ta küçük smoke test yapılmadan canlı sözleşme uyumu iddia edilmez.
