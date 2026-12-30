# TN Service Guide

The source lives under _directory to stay separate from the existing Knox Pages website. Open site/index.html for a local preview. Douglas Lake has a separate hub and four town guides. The Norris Lake hub connects twelve service guides and thirteen town guides. Only towns with a listed marina link to a filtered result.

Run python -B check.py with Playwright and Edge, or set TN_BROWSER=chrome for Chrome. Use python package.py preview.zip for an offline copy. Preview pages have noindex and block crawling. Neither setting controls access.

## Release

- Review operator sources and confirm all links and prices. Request independent review and verify the release guard on the exact accepted source revision.
- Run python -B test_package.py. Release packaging adds schema.org data (site, page, breadcrumbs and operator listings), link-preview tags and sitemap lastmod taken only from each page's small-print "checked" date, which means last verified. Only articles marked data-listing become business entries; each needs an h2 name and the operator's link. Previews get none of these.
- Run python package.py launch.zip --release-domain tnserviceguide.com. Check the 42 generated files including three 1200 × 630 PNG link previews, thirty-three sitemap entries, canonical links and HTTPS. Publish only those files to stone84949/tn-service-guide. Preserve its CNAME, .nojekyll and public verification files. Keep the prior site revision available for rollback.
- Check town links and facility combinations on mobile and desktop. Submit only new or updated URLs to IndexNow. Keep crawler checks separate from actual search visits.

## Visitor counts and inbox

Only after confirming the account in the owner dashboard, add --goatcounter ACCOUNT to the approved release command. Without that flag there is no tracking. Check a sample visit in the private dashboard before relying on totals. Compare only the page path and referring site. Missing referrals remain unknown. Repackage without the flag to remove measurement.

The two About links prefill separate subjects. Apply the matching Gmail label manually. Confirm consent before forwarding any request. Never collect entry codes or dates away.

## Design checks for every new guide

Use the same cream paper, forest green, amber controls, serif headings and local illustration. Keep pricing units together, identify the source for coverage, and separate advertised facts from availability. Make the most useful comparison readable without JavaScript. Preserve incoming campaign parameters when a visitor changes filters. Check phone, tablet and desktop layouts, keyboard access, visible selection, tap targets, empty states and direct links. Run check.py and inspect screenshots using TN_SCREEN as the output filename prefix.

## Norris Lake inquiry test

The three homeowner pages use the existing Knox address and fixed subjects starting with
`TN Guide - Homeowners - Norris Lake - ` followed by Home watch, Home watch cost or Rental turnover.
Count a received, non-test conversation once. A draft, a click and a copied checklist are not inquiries.
Record the original page even if the conversation later changes services. Do not collect form data,
customer names or addresses in reports. Ask for permission before any introduction.
