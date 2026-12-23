# SEO and performance audit notes

Audit date: 9 December 2026

## Scope and source control

The repository `MYG-1107/SITER-Academy-Norway` contains the static SITER Academy Norway site for `siteracademynorge.no`, plus the EJITE public pages under `/ejite/`. Its `CNAME` file points to `siteracademynorge.no`.

The separate legacy domain `siteracademy.no` is not configured in this repository. On the audit date, its root URL redirected to a registrar parking page. A historical indexed `/courses/` page was still discoverable, but that does not establish that the old site is currently hosted or editable. No separate GitHub source repository for that domain was available in the connected GitHub account. Do not publish this repository to `siteracademy.no` without confirming its owner, current hosting, DNS and intended canonical domain.

## Audit checklist for the repository-managed site

| Check | Finding / implementation |
| --- | --- |
| `sitemap.xml` | Present. Contains HTTPS canonical URLs for SITER and EJITE, plus localized alternates and image entries for the editorial blog pages. The CI checker validates XML, canonical URLs, hreflang targets and sitemap membership. |
| `robots.txt` | Present. Allows public crawling and declares the absolute sitemap URL. |
| `noindex` | Do not remove every noindex directive. Keep it on the 404 page, retired pages and legacy/duplicate URL aliases. Canonical pages remain indexable and are required to be represented in the sitemap. |
| Canonical tags | Required by the CI checker on indexable pages and matched against sitemap URLs. |
| Meta titles | Required on indexable pages by CI. |
| Meta descriptions | Required on indexable pages by CI. |
| Heading hierarchy | CI requires one H1 and now checks that the first content heading is H1. |
| Image alt text | CI checks that every image has an alt attribute and a usable image source. Empty alt remains valid for genuinely decorative images. |
| Internal links | CI resolves same-site page and asset links against the repository and fails on missing local targets. External third-party destinations are not exhaustively checked by this offline validation. |
| Broken links | Broken internal page/asset paths are checked in CI. External links should be periodically checked separately because third-party URLs can change. |
| Core Web Vitals | Added preconnect hints for key font/image CDNs to generated locale pages; prioritized the active SITER homepage hero image; enabled asynchronous image decoding and deferred loading for offscreen images; enabled offscreen section rendering optimizations in both shared stylesheets. Validate the field metrics in PageSpeed Insights / Search Console after deployment. |
| HTTPS | Canonical URLs, sitemap URLs and first-party URLs are HTTPS. CI now rejects first-party HTTP links. A server-side HTTP-to-HTTPS redirect / hosting “Force HTTPS” setting must also be enabled at the domain host; a static repository file cannot switch that hosting setting. |
| URL slugs | Canonical pages use readable directory-style paths with trailing slashes. Legacy paths should remain aliases with canonical references and noindex, rather than being added to the sitemap as duplicate pages. |
| Open Graph image | CI now requires an absolute HTTPS `og:image` on each indexable page. Generated locale pages include descriptive `og:image:alt` values. |

## Google Tag Manager

Keep the existing Google Tag Manager container `GTM-PZ63RRCV`. Every canonical content page must load exactly one `https://www.googletagmanager.com/gtm.js?id=GTM-PZ63RRCV` script inside its HTML `<head>`. The validator checks the loader location and duplicate count across all HTML pages; intentional immediate-redirect aliases are exempt because the browser proceeds to their canonical destination. Do not add a second container or a separate direct Google Analytics tag unless it has been verified as part of the intended GTM setup.

## Hosting actions still required

1. In the hosting control panel for `siteracademynorge.no`, enable **Force HTTPS / Always use HTTPS** and verify that an HTTP request receives a permanent redirect to the HTTPS URL.
2. Restore the intended site hosting and DNS for `siteracademy.no` before attempting to publish SEO metadata there. The domain currently resolves to a parking page, and this repository is not configured to deploy to it.
3. After deployment, check both canonical domains with Google Search Console URL Inspection, submit the XML sitemap, and review Core Web Vitals field data. Repository validation cannot certify Google indexing or real-user performance scores.
