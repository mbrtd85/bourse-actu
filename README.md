# Bourse Actu

Veille boursière automatique : cotations des principaux indices et actions,
actualités classées par **horizon d'investissement** (court / moyen / long terme).

## Ce que contient le site

- **Indices mondiaux** : CAC 40, S&P 500, Nasdaq, Dow Jones, Euro Stoxx 50, Nikkei 225 —
  cours et performances 1 jour / 1 mois / 1 an / 5 ans / 10 ans
- **Actions suivies** : LVMH, Airbus, TotalEnergies, L'Oréal, Sanofi, BNP Paribas,
  Apple, Microsoft, NVIDIA, Amazon
- **Actualités en 3 sections** : chaque titre est classé par mots-clés selon l'horizon
  auquel il se rapporte le mieux
- **Avertissement légal** affiché en permanence sur le site

## Utilisation

```bash
python3 build.py
```

Génère (ou met à jour) `index.html`. Aucune dépendance : Python 3 standard uniquement.

Ouvrez ensuite `index.html` dans un navigateur, ou activez **GitHub Pages**
(Settings → Pages → déployer depuis la branche `main`, dossier racine) pour consulter
le site en ligne.

## Actualisation automatique

Un workflow GitHub Actions (`.github/workflows/update.yml`) régénère la page
**du lundi au vendredi à 6 h UTC** et committe les changements. Il peut aussi être
lancé manuellement depuis l'onglet **Actions** du dépôt.

## Personnalisation

Éditez les listes `INDICES` et `ACTIONS` en haut de `build.py` pour changer les
valeurs suivies (tickers au format Yahoo Finance : `.PA` pour Paris, `.DE` pour
Francfort, sans suffixe pour les États-Unis).

## Sources de données

- Cotations et historique : endpoint public chart de Yahoo Finance
- Actualités : flux RSS Yahoo Finance

## ⚠️ Avertissement

Ce projet est un outil de **veille informative**. Il ne constitue **pas un conseil
en investissement** ni une recommandation personnalisée au sens de la réglementation.
Les performances passées ne préjugent pas des performances futures, et tout
investissement comporte un risque de perte en capital. Consultez un conseiller
en gestion de patrimoine agréé avant toute décision.
