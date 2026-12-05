#!/usr/bin/env python3
"""Genere le site de veille boursiere (index.html) a partir de donnees publiques gratuites.

Aucune dependance externe : Python 3 standard uniquement.

Utilisation :
    python3 build.py

Sources :
    - Cotations et historique : Yahoo Finance (endpoint public chart)
    - Actualites : flux RSS Yahoo Finance
"""

import html
import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "index.html"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

INDICES = [
    ("^FCHI", "CAC 40"),
    ("^GSPC", "S&P 500"),
    ("^IXIC", "Nasdaq"),
    ("^DJI", "Dow Jones"),
    ("^STOXX50E", "Euro Stoxx 50"),
    ("^N225", "Nikkei 225"),
]

ACTIONS = [
    ("MC.PA", "LVMH"),
    ("AIR.PA", "Airbus"),
    ("TTE.PA", "TotalEnergies"),
    ("OR.PA", "L'Oréal"),
    ("SAN.PA", "Sanofi"),
    ("BNP.PA", "BNP Paribas"),
    ("AAPL", "Apple"),
    ("MSFT", "Microsoft"),
    ("NVDA", "NVIDIA"),
    ("AMZN", "Amazon"),
]

HORIZONS = {
    "court": {
        "titre": "Court terme (jours / semaines)",
        "description": "Actualités à effet immédiat : résultats, annonces, variations brutales.",
        "mots_cles": [
            "results", "earnings", "quarter", "trimestre", "annonce", "announces",
            "surge", "plunge", "slump", "jump", "falls", "rises", "bonds", "plunges",
            "warning", "profit warning", "recall", "probe", "raid", "short",
        ],
    },
    "moyen": {
        "titre": "Moyen terme (mois)",
        "description": "Tendances sectorielles, guidance, cycles économiques, publications semestrielles.",
        "mots_cles": [
            "guidance", "outlook", "forecast", "sector", "secteur", "half-year", "semestriels",
            "market share", "production", "deliveries", "livraisons", "orders", "carnet",
            "regulation", "tariff", "taxe", "inflation", "rates", "taux", "ecb", "fed",
        ],
    },
    "long": {
        "titre": "Long terme (années)",
        "description": "Fondamentaux, dividendes, transformations stratégiques, thèmes structurels.",
        "mots_cles": [
            "dividend", "dividende", "buyback", "acquisition", "merger", "fusion", "strategic",
            "transformation", "ai", "artificial intelligence", "energy transition", "renewable",
            "electric", "r&d", "patent", "expansion", "investment plan", "plan d'investissement",
        ],
    },
}


def http_get(url: str, timeout: int = 20) -> bytes:
    requete = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(requete, timeout=timeout) as reponse:
        return reponse.read()


def recuperer_cotation(ticker: str) -> dict | None:
    """Recupere le cours et les performances 1 jour / 1 mois / 1 / 5 / 10 ans."""
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}"
        "?range=10y&interval=1d"
    )
    try:
        donnees = json.loads(http_get(url))
        meta = donnees["chart"]["result"][0]["meta"]
        horodatages = donnees["chart"]["result"][0].get("timestamp") or []
        clotures_brutes = donnees["chart"]["result"][0]["indicators"]["quote"][0].get("close") or []
        points = [(t, c) for t, c in zip(horodatages, clotures_brutes) if c is not None]
    except Exception:
        return None

    cours = meta.get("regularMarketPrice")
    if cours is None or not points:
        return None

    def performance(jours: int) -> float | None:
        cible = points[-1][0] - jours * 86400
        for t, c in points:
            if t >= cible:
                return (cours / c - 1) * 100
        return None

    precedent = points[-1][1]
    return {
        "ticker": ticker,
        "cours": cours,
        "devise": meta.get("currency", ""),
        "jour": (cours / precedent - 1) * 100 if precedent else None,
        "mois": performance(30),
        "an": performance(365),
        "5a": performance(5 * 365 + 1),
        "10a": performance(10 * 365 + 2),
    }


def recuperer_actualites(ticker: str) -> list[dict]:
    """Recupere les derniers titres du flux RSS Yahoo Finance d'un ticker."""
    url = (
        "https://feeds.finance.yahoo.com/rss/2.0/headline"
        f"?s={urllib.parse.quote(ticker)}&region=FR&lang=fr-FR"
    )
    try:
        racine = ET.fromstring(http_get(url))
    except Exception:
        return []

    titres = []
    for item in racine.iter("item"):
        titre = (item.findtext("title") or "").strip()
        lien = (item.findtext("link") or "").strip()
        date = (item.findtext("pubDate") or "").strip()
        if titre:
            titres.append({"ticker": ticker, "titre": titre, "lien": lien, "date": date})
    return titres[:8]


def classer_horizon(titre: str) -> str:
    titre_min = titre.lower()
    for horizon in ("long", "moyen", "court"):
        if any(mot in titre_min for mot in HORIZONS[horizon]["mots_cles"]):
            return horizon
    return "moyen"


def formater_pourcent(valeur: float | None) -> str:
    if valeur is None:
        return '<span class="neutre">—</span>'
    classe = "positif" if valeur >= 0 else "negatif"
    signe = "+" if valeur >= 0 else ""
    return f'<span class="{classe}">{signe}{valeur:.2f}\u202f%</span>'


def ligne_cotation(cotation: dict, label: str, indice: bool) -> str:
    nom = f"{html.escape(label)} <code>{html.escape(cotation['ticker'])}</code>"
    cours = f"{cotation['cours']:,.2f}".replace(",", " ").replace(".", ",")
    devise = html.escape(cotation.get("devise") or "")
    cles = ("jour", "mois", "an", "5a", "10a") if indice else ("jour", "mois", "an")
    cellules = "".join(f"<td>{formater_pourcent(cotation[c])}</td>" for c in cles)
    return (
        f"<tr class=\"{'indice' if indice else ''}\">"
        f"<td>{nom}</td><td>{cours}\u202f{devise}</td>"
        f"{cellules}</tr>"
    )


def carte_actualite(item: dict, horizon: str) -> str:
    badge = html.escape(item["ticker"])
    date = html.escape(item["date"])
    titre = html.escape(item["titre"])
    lien = html.escape(item["lien"], quote=True)
    return (
        f'<li class="carte {horizon}">'
        f'<span class="badge">{badge}</span>'
        f'<a href="{lien}" target="_blank" rel="noopener">{titre}</a>'
        f'<time>{date}</time></li>'
    )


def generer_html(cotations: list[dict], actualites: list[dict]) -> str:
    maintenant = datetime.now(timezone.utc).strftime("%d/%m/%Y à %H:%M UTC")

    lignes_indices = "\n".join(
        ligne_cotation(c, label, True)
        for c, label in cotations
        if c is not None and c["ticker"] in {t for t, _ in INDICES}
    )
    lignes_actions = "\n".join(
        ligne_cotation(c, label, False)
        for c, label in cotations
        if c is not None and c["ticker"] in {t for t, _ in ACTIONS}
    )

    sections = ""
    for cle in ("court", "moyen", "long"):
        h = HORIZONS[cle]
        items = [carte_actualite(a, cle) for a in actualites if a["horizon"] == cle]
        liste = "\n".join(items) or '<li class="carte">Aucune actualité récupérée pour cet horizon.</li>'
        sections += f'<section><h2>{h["titre"]}</h2><p>{h["description"]}</p><ul>{liste}</ul></section>'

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bourse Actu — Veille boursière</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font-family: system-ui, sans-serif; margin: 0 auto; max-width: 60rem; padding: 1rem; line-height: 1.5; }}
h1 {{ margin-bottom: 0; }}
.maj {{ color: gray; font-size: .9rem; }}
.avertissement {{ border: 2px solid #c88; background: #fdf3f3; border-radius: 8px; padding: .75rem 1rem; margin: 1rem 0; }}
table {{ border-collapse: collapse; width: 100%; margin: .5rem 0 1.5rem; }}
th, td {{ text-align: left; padding: .45rem .6rem; border-bottom: 1px solid #ddd; }}
tr.indice {{ font-weight: 600; background: rgba(0,0,0,.03); }}
.positif {{ color: #1a7f37; font-weight: 600; }}
.negatif {{ color: #c0392b; font-weight: 600; }}
.neutre {{ color: gray; }}
section h2 {{ border-bottom: 2px solid currentColor; padding-bottom: .3rem; }}
ul {{ list-style: none; padding: 0; }}
.carte {{ background: rgba(0,0,0,.04); border-radius: 8px; padding: .6rem .8rem; margin: .5rem 0; display: flex; gap: .6rem; align-items: baseline; flex-wrap: wrap; }}
.carte a {{ text-decoration: none; }}
.carte a:hover {{ text-decoration: underline; }}
.badge {{ background: #24292f; color: #fff; border-radius: 6px; padding: .1rem .45rem; font-size: .8rem; }}
time {{ color: gray; font-size: .8rem; margin-left: auto; }}
code {{ font-size: .8rem; color: gray; }}
footer {{ color: gray; font-size: .85rem; margin-top: 2rem; border-top: 1px solid #ddd; padding-top: 1rem; }}
@media (prefers-color-scheme: dark) {{
  body {{ background: #111; color: #eee; }}
  tr.indice, .carte {{ background: rgba(255,255,255,.06); }}
  th, td, footer {{ border-color: #333; }}
  .avertissement {{ background: #2a1d1d; }}
}}
</style>
</head>
<body>
<h1>📈 Bourse Actu</h1>
<p class="maj">Généré le {maintenant} — données publiques Yahoo Finance</p>

<div class="avertissement">
<strong>⚠️ Avertissement :</strong> cette page est un outil de <em>veille informative</em>.
Elle ne constitue <strong>pas un conseil en investissement</strong> ni une recommandation
personnalisée. Les performances passées ne préjugent pas des performances futures.
Tout investissement en bourse comporte un risque de perte en capital. Consultez un
conseiller en gestion de patrimoine agréé avant toute décision.
</div>

<h2>Indices mondiaux</h2>
<table>
<tr><th>Indice</th><th>Cours</th><th>1 jour</th><th>1 mois</th><th>1 an</th><th>5 ans</th><th>10 ans</th></tr>
{lignes_indices}
</table>

<h2>Actions suivies</h2>
<table>
<tr><th>Action</th><th>Cours</th><th>1 jour</th><th>1 mois</th><th>1 an</th></tr>
{lignes_actions}
</table>

{sections}

<footer>
Sources : Yahoo Finance (cotations et flux RSS). Page générée automatiquement par
<code>build.py</code> — voir le <a href="https://github.com/mbrtd85/bourse-actu">dépôt</a>.
</footer>
</body>
</html>
"""


def main() -> None:
    cotations: list[tuple[dict | None, str]] = []
    for ticker, label in INDICES + ACTIONS:
        cotations.append((recuperer_cotation(ticker), label))

    titres: list[dict] = []
    tickers_actus = {t for t, _ in INDICES[:2]} | {t for t, _ in ACTIONS}
    for ticker in sorted(tickers_actus):
        for item in recuperer_actualites(ticker):
            item["horizon"] = classer_horizon(item["titre"])
            titres.append(item)

    titres.sort(key=lambda i: i["date"], reverse=True)
    titres = titres[:45]

    OUTPUT.write_text(generer_html(cotations, titres), encoding="utf-8")
    print(f"OK : {OUTPUT} généré ({len(titres)} actualités, "
          f"{sum(1 for c, _ in cotations if c)} cotations)")


if __name__ == "__main__":
    main()
