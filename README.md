# Fiat Panis Coin Atlas

Explore the world’s FAO coins.

Fiat Panis Coin Atlas is an independent, searchable React + Tailwind CSS reference built from [Michael’s Fiat Panis catalogue](https://www.fiat-panis.de/).

- Project name: **Fiat Panis Coin Atlas**
- Repository name: `fiat-panis-coin-atlas`
- Vercel project name: `fiat-panis-coin-atlas`

## Run locally

```powershell
npm install
npm run dev
```

Open http://localhost:5173. `npm run build` creates the static site in `dist/`; `npm run preview` previews it. Deploy `dist/` to a static host at the domain root. No backend or API keys are required.

## Deploy on Vercel

Create or rename the Git repository to `fiat-panis-coin-atlas`, then import it into Vercel with the project name `fiat-panis-coin-atlas`. Use the **Vite** framework preset, `npm run build` as the build command, and `dist` as the output directory. No environment variables are needed.

The intended default address is `https://fiat-panis-coin-atlas.vercel.app`, subject to availability. Repository: [sannlynnhtun-coding/fiat-panis-coin-atlas](https://github.com/sannlynnhtun-coding/fiat-panis-coin-atlas). The production branch is `main`. Vercel build settings are checked in as `vercel.json`.

## Features

- Full-text search across countries, denominations, years, source notes, specifications and catalogue references; English country names and original German names are supported.
- Country, decade and material filters; chronological sorting; grid and list views.
- Coin detail dialogs with locally downloaded photographs and original source links.
- Saved coins stored on the visitor's device using localStorage.
- Downloadable JSON catalogue, responsive layout, keyboard controls and empty/error states.

## Source snapshot

`archive/` contains downloaded original catalogue HTML. `public/images/` contains downloaded coin photographs. `public/data/catalogue.json` contains structured records, source URLs and retrieval metadata. `archive/import-report.json` records coverage and failed downloads.

The source combines multiple years in some records. Entry totals differ from the source's total of known coin variants. Some listed countries have no linked page, and some coins have index listings without detailed records. Missing fields remain unspecified. English translations are shown by default. The original German descriptions, historical country labels and notes about uncertain FAO attribution are retained in every record and remain searchable. Quoted inscriptions, numeric values and stable record IDs are preserved. Country names use an explicit English mapping; descriptions, technical details and notes use Google machine translation with a coin terminology glossary. Translations may contain errors; readers can expand “View original German” in each coin record to compare the source.

## Refresh the import

```powershell
python -m pip install -r scripts/requirements.txt
python scripts/import_catalogue.py
python scripts/enrich_index.py
python scripts/translate_catalogue.py
npm run build
```

The importer uses cached HTML and images. The translation script caches translations in `archive/english-translations-v2.json` so reruns do not translate unchanged text again. New uncached public catalogue text is sent to Google Translate; the generated website uses local JSON and needs no translation API at runtime. To obtain a fresh remote snapshot, move the existing `archive/` and `public/images/` directories aside first. Update the retrieval date in the importer when taking a new snapshot.

## Verification

With the dev server running, `node scripts/check-ui.mjs` checks search, details, saved persistence, empty states, English country aliases and mobile overflow using Microsoft Edge. It writes desktop and mobile screenshots. `node scripts/check-translations.mjs` checks English display, bilingual search and the original German disclosure. `python scripts/validate_translations.py` checks translation coverage, preserved inscriptions and missing placeholders.

## Attribution and public publication

Original catalogue: Michael's Fiat Panis website. Original text, photographs and research remain the property of their respective authors/contributors. No license granting public republication was established. Confirm the necessary permissions before publicly hosting the downloaded text and images. This project is independent and is not an official FAO website.
