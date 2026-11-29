# 21 Günlük satış kadansı

Bu plan, yalnızca yerel mock ortamında sınanmıştır. Gerçek sandboxın saati ve mesaj teslimi organizatör tarafından yönetileceği için ajan zamanı kendisi ilerletmez.

| Dönem | Ajanın davranışı | Koruma |
|---|---|---|
| Gün 1 | İzinli kanalda rolü ve ihtiyacı öğrenir; uygun bileti sunucudan fiyatlar. | Tek kapanış sorusu; fiyat ve indirim uydurulmaz. |
| Gün 2–4 | Müşteri yazarsa sorusunu yanıtlar. | Sessiz müşteriye tekrar tekrar yazmaz. |
| Gün 5–7 | “Haftaya” diyenlere, söyledikleri zamana yakın nazik hatırlatma. | Hatırlatma satış sorusu içermez. |
| Gün 8–11 | Takvim/maaş günü gibi açık bir sebep varsa o zamana göre takip. | Onay olmadan sipariş yok. |
| Gün 12–17 | Gelen itirazı somut biçimde yanıtlar; yeni ihtiyaç varsa tekrar eşleştirir. | Rol-uygun paketi otomatik olarak daha düşük pakete çevirmez. |
| Gün 18–20 | “Son anda karar veririm” diyenler için uygun takip. | Son gün baskısı veya sahte kıtlık yok. |
| Gün 21 | Açık konuşmaları CRM’de bırakır; yeni otomatik temas başlatmaz. | Opt-out ve iletişim izni her zaman önceliklidir. |

Yerel test koşucusu saatini mock içinde 21. güne kadar ilerletir; bu nedenle rapordaki `campaign_days_simulated` alanı takibin gerçekten gün gün sınandığını gösterir. Gerçek maliyet/marj verisi API sözleşmesinde olmadığı için rapor **geliri** hesaplar, kârı uydurmaz.

Her temas sonrası en fazla bir otomatik takip yapılır. Müşteri yeni ve açık bir zaman isteği verirse bir ek takip planlanabilir; toplam otomatik takip üst sınırı ikidir. Hedef, her kişiye uygun en yüksek doğrulanabilir değeri sunarak geliri artırmaktır: yanlış pakete yönlendirme, uydurma indirim, tekrar eden kapanış ve baskı kısa vadeli metrikleri şişirse bile güveni ve kurallara uyumu bozar.
