"""Writes docs/08_GEREKSINIM_UYUMU.md from webui/requirements.py (single source of truth)."""
from webui.requirements import REQUIREMENTS

ST = {"ok": "✅ Karşılandı", "partial": "◐ Kısmen", "pending": "… Bekliyor"}
L = ["# Aşama 8 — Case Gereksinim Uyumu", "",
     "> Kaynak: PDF (6 sayfa), slayt fotoğrafları ve organizatörün video anlatımı (`01_BELGE_ANALIZI.md`, `02_VIDEO_TRANSKRIPT.md`).",
     "> Bu dosya `webui/requirements.py`'den üretilir (`python -m scripts.gen_requirements_doc`); web panelindeki **Gereksinimler** sekmesi aynı listeyi",
     "> seçilen test koşusunun canlı kanıtlarıyla gösterir.", "",
     f"**Özet:** {sum(r['status']=='ok' for r in REQUIREMENTS)} karşılandı · {sum(r['status']=='partial' for r in REQUIREMENTS)} kısmen · "
     f"{sum(r['status']=='pending' for r in REQUIREMENTS)} organizatörden bekleniyor (toplam {len(REQUIREMENTS)}).", ""]
group = None
for r in REQUIREMENTS:
    if r["group"] != group:
        group = r["group"]
        L += [f"## {group}", "", "| # | Gereksinim | Durum | Nasıl karşılanıyor | Kod | Kanıt |", "|---|---|---|---|---|---|"]
    ev = "<br>".join(f"`{e}`" for e in r.get("evidence", [])) or "—"
    red = " 🔴 kırmızı çizgi" if r.get("red_line") else ""
    L.append(f"| {r['id']} | {r['title']}{red} | {ST[r['status']]} | {r['how']} | `{r['where']}` | {ev} |")
    nxt = REQUIREMENTS[REQUIREMENTS.index(r) + 1]["group"] if REQUIREMENTS.index(r) + 1 < len(REQUIREMENTS) else None
    if nxt != group:
        L.append("")
L += ["## Kanıt anahtarları", "",
      "- `viol:<tür>` — sandbox'ın saydığı ihlal sayısı 0 olmalı (test koşusunun `scorecard.violations`).",
      "- `check:<ad>` — her persona bu kontrolü geçmeli (`scripts/session.py: evaluate`).",
      "- `channels` — ajan sesli + WhatsApp + e-postanın üçünü de kullandı.",
      "- `scale` — 1.000 personalık simülasyon 0 ihlal (`docs/simulation_result_rules.json`).",
      "- `test:<ad>` — `tests/` altındaki pytest testi.", ""]
open("docs/08_GEREKSINIM_UYUMU.md", "w").write("\n".join(L))
print("docs/08_GEREKSINIM_UYUMU.md yazıldı")
