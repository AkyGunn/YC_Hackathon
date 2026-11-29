# Veri sınırları, teklif ve takip politikası

Bu belge yerel test panelinin neyi gösterdiğini ve ajanın neyi kullanabildiğini açıklar. Organizatör sandbox'ına istek atılmadan hazırlanmıştır.

## Ajanın bildiği ve bilmediği

Ajan yalnız sözleşmede yayınlanan CRM alanlarını kullanır: ad, şehir/ülke/pazar, segment, izinler ve tercih edilen dil/kanal, kaynak, niyet/deal aşaması, zaman dilimi ve daha önceki konuşma. `segment` bir başlangıç hipotezidir; müşteri düzeltebilir. Bu yüzden ilk mesaj rolü tekrar tekrar sormaz; hedef/öncelik sorar.

Yerel test personasının gizli hikâyesi, bütçe eşiği, satın alma niyeti, karar günü ve test beklentisi müşteriyi canlandırmak içindir. Bunlar ajanın çağrı/mesaj bağlamına verilmez. Web panelindeki test persona ayrıntıları da yalnız geliştirici/jüri gözlemidir; üretim CRM ekranı değildir.

## Fiyat ve paket

1. Paket, yayınlanmış katalogdaki erişim ve müşterinin söylediği ihtiyaç/katılımcı sayısına göre seçilir.
2. Tutar yalnız `POST /quotes` yanıtından gelir. Model hiçbir tutar, para birimi, indirim veya kampanya kodu üretemez.
3. İlk quote, fiyat uygunluğu kontrolüdür. `eligible_campaigns` dönüyorsa adapter yalnız bu listeden en avantajlı pozitif indirimi seçer ve aynı paketi sunucuya yeniden quote ettirir.
4. Müşteriye yalnız son, sunucu onaylı quote gösterilir. Paneldeki ara liste-fiyatı kaydı denetim içindir ve açıkça “müşteriye gönderilmedi” diye etiketlenir.
5. Müşteri açıkça aynı teklif için “evet” demeden sipariş yazılamaz. Teklif süresi dolarsa yeni quote alınır ve yeniden açık onay istenir.

Bu yaklaşım, geçerli kampanyayı kaçırmadan fiyat uydurmayı engeller. Gerçek sandbox `eligible_campaigns` alanını farklı verirse adapter gerçek sözleşmeye göre güncellenmelidir.

## 21 günlük insanî takip

- Gün 1: tanışma ve ihtiyaç keşfi; ilk mesaj satış baskısı veya kampanya sonu iddiası içermez.
- Müşteri “haftaya”, “maaş günü”, “uçuşlara bakacağım” ya da “ortağımla konuşacağım” gibi net zaman işareti verirse gün ve tercih edilen kanal kaydedilir.
- Takip, o gün geldiğinde bir kez, yalnız izinli/istenen kanaldan ve soru cevaplamaya davet eden sakin bir mesajla yapılır.
- İkinci otomatik takip yalnız müşterinin yeni bir zaman isteğiyle mümkündür. Opt-out, kesin ret, mevcut satın alma veya izin yokluğu akışı kapatır.

Yerel koşu mock saatini gün 1–21 ilerletir ve her mesajda gün numarasını gösterir. Gerçek sunucunun saati ve teslimat davranışı bu kanıtın kapsamı dışındadır.

## Gelir ve kâr

Panel doğrulanmış sipariş gelirini gösterir. Organizasyon maliyeti, komisyon, iade olasılığı veya marj verisi olmadan kâr hesaplanamaz. Bu nedenle “en yüksek kâr” hedefi, mevcut veride “kurallara uygun en yüksek doğrulanmış gelir” olarak raporlanır; gerçek kâr optimizasyonu için organizatörden maliyet/marj alanı gerekir.
