# SITER multilingual routes

The repository supports 22 language codes for both the main SITER Academy website and EJITE:

`en, no, sv, da, fi, de, fr, es, it, pt, nl, pl, uk, el, cs, ro, hu, ar, hi, ja, ko, zh`.

## Route model

- Main-site home routes: `/{lang}/`
- Main-site English detail pages: `/en/{page}/`
- EJITE home routes: `/ejite/{lang}/`
- EJITE English detail pages: `/ejite/en/{page}/`

The English page trees preserve the existing full programme, support, journal, policy and submission copy. The non-English dictionaries currently localize the home/section landing experience, metadata, navigation and calls to action. Detailed course, policy, submission and review pages without a reviewed translation deliberately fall back to the selected language's landing page in the language selector. They are not presented as translated content.

## Translation files

- `locales/site/{lang}.json`: main-site copy and metadata.
- `locales/ejite/{lang}.json`: EJITE copy and metadata.
- `locales/route-manifest.json`: available routes by language and scope.
- `locales/seo-metadata.json`: localized SEO titles, descriptions and keyword phrases for SITER and EJITE in every supported language.

Use the English dictionary as the key reference. Preserve the same key names when adding translations. Keep the journal name, legal entity names, programme names and policy details accurate; do not translate a credential or organization name into a different credential or organization.

## Build and validation

Run from the repository root:

```bash
python scripts/build_locales.py
python scripts/build_locales.py --check
python scripts/check_site.py
node --check assets/js/locale-switcher.js
```

The generator renders the non-English landing pages using the matching localized SEO title, description and keyword set, normalizes legacy EJITE structured-data URLs, rebuilds the route manifest and regenerates the XML sitemap with `xhtml:link` hreflang alternates. The static validator checks the generated routes, locale dictionaries, canonical URLs, hreflang destinations, structured data, image alt text, internal assets and sitemap entries.

Arabic uses `dir="rtl"`; the other supported locales use `dir="ltr"`. The language preference is stored in `localStorage` and shared between the main site and EJITE.

## EJITE page imagery and detailed-page SEO

`locales/ejite/page-images-seo.json` is the source-of-truth catalogue for EJITE detail-page keyword phrases, contextual editorial photographs and localized image alt text. `python scripts/build_locales.py` applies the catalogue to every EJITE HTML page, including the localized home routes and legacy aliases. It adds a visible image, contextual Open Graph/Twitter image metadata, page-specific keywords and consistent social titles/descriptions.

The EJITE detailed editorial, policy, submission and proceedings pages remain English-only until their full page content has been translated and reviewed. The language switcher must not claim an alternate-language page exists when it does not.

## Legacy URL consolidation and live crawling checks

- `locales/legacy-redirects.json` is the source of truth for 90 historical, unprefixed URL mappings. Do not add these aliases to the XML sitemap.
- The locale build writes an immediate (zero-second) meta-refresh redirect and a canonical link to each preferred language-prefixed destination. This is the permanent-style redirect fallback for the current static hosting setup; use a server-side 301/308 if the hosting platform later provides redirect rules.
- The build also rewrites internal anchor links that still point to one of the legacy aliases, so navigation points directly to the canonical destination.
- `sitemap.xml` contains only self-canonical, indexable routes. Its `lastmod` values are obtained from the latest Git content commit when repository history is available; the generator omits `lastmod` rather than inventing a build date when history is unavailable.
- The **Live Search Crawling Audit** workflow checks every sitemap URL and every legacy redirect using a Googlebot-style user agent. A 403 is retried with a normal browser user agent to distinguish a likely bot-specific block from a general access problem. This simulation is diagnostic only; Googlebot identity must be confirmed from Google's published IP ranges or reverse-DNS verification before changing a firewall or CDN rule.

Run the live audit manually from GitHub Actions after a deployment, or allow its daily schedule to check the published site.
