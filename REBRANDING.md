# Rebranding guide

The product was renamed **Proofwright → Proofwright**. This file records what has been
centralised, what still needs a human, and what was deliberately left alone.

## Where the identity lives

| Surface | File | Notes |
| --- | --- | --- |
| Web app | `frontend/src/lib/brand.ts` | name, wordmark, letters, product name, site URL, support email, logo, share image, spelling sequence |
| API + email | `backend/app/brand.py` | `BRAND_NAME`, `PRODUCT_NAME`, `API_TITLE`, `API_SERVICE_LABEL`, `SUPPORT_EMAIL` |
| Powered-by strip | `frontend/src/lib/techStack.tsx` | tool list, links, official icon paths and colours |
| Static shell | `frontend/index.html` | `<title>`, meta, OG/Twitter tags, JSON-LD, boot animation — static HTML, cannot import the modules above |
| Push worker | `frontend/public/sw.js` | notification title fallback |

Both modules read env overrides, so a rename without touching code is possible:

```bash
# frontend build time
VITE_BRAND_NAME=Proofwright
VITE_BRAND_PRODUCT_NAME="Proofwright CV"
VITE_SITE_URL=https://your-domain.example
VITE_BRAND_SUPPORT_EMAIL=hello@your-domain.example
VITE_BRAND_LOGO=/proofwright.png          # optional; omit for the CSS monogram

# backend runtime
BRAND_NAME=Proofwright
BRAND_PRODUCT_NAME="Proofwright CV"
BRAND_API_TITLE="Proofwright API"
BRAND_SUPPORT_EMAIL=hello@your-domain.example
```

## Renaming again (checklist)

1. Set the env vars above (or edit the defaults in `brand.ts` / `brand.py`).
2. Update `frontend/index.html` (title, description, OG/Twitter, JSON-LD, boot
   animation word) and `frontend/public/sw.js` — they are static and not wired to
   `brand.ts`.
3. Put the logo files in `frontend/public/` and point `VITE_BRAND_LOGO` at one.
   Until then the UI shows the previous artwork / a CSS monogram; nothing is broken.
4. `grep -rn "Proofwright\|Proofwright" . --exclude-dir=node_modules` should return only the
   intentional legacy/domain strings listed below.

## Left alone on purpose — needs you

These carry the old identity but are coupled to infrastructure, accounts or data.
Changing them here would break something, so they need to be handled consciously.

**Domain & email (not changed yet, by request)**
- `axiomcv.site` appears in: canonical/OG/JSON-LD tags in `index.html`, `Seo.tsx`,
  `sitemap.xml`, `robots.txt`, the VAPID push subject, and the default site URL in
  `brand.ts` / `brand.py`.
- Mailboxes used in the app and backend: `hello@axiomcv.site`, `admin@axiomcv.site`.
- DNS: A/CNAME records, TLS certificate, SPF/DKIM/DMARC for outbound mail.
- Google Search Console / analytics properties and any submitted sitemap URL.
- When the new domain exists: set `VITE_SITE_URL` + `BRAND_*` env vars, replace the
  literal URLs in `index.html`, `public/sitemap.xml`, `public/robots.txt`, then
  re-submit the sitemap and add a 301 from the old domain.

**Accounts & integrations**
- OAuth redirect URIs (Google, GitHub) are registered per-domain in the provider
  consoles and must be re-added for the new domain before switching.
- Groq, Adzuna and RapidAPI keys/accounts are unchanged by the rename.
- Social handles / GitHub org name / any app-store or directory listings.
- Already-generated PDFs contain QR codes pointing at the old domain. They cannot
  be edited retroactively — regenerate them from the app after the domain moves.

**Artwork & legal**
- A new logo, favicon, OG/share image and the app screenshots in
  `frontend/public/assets/screenshots/` still show old-brand chrome.
- The name **Proofwright** has not been trademark- or domain-cleared. Check
  UK IPO / EUIPO / USPTO and the obvious TLDs before printing anything.

## Not renamed — data compatibility

These strings look like branding but are persisted keys, wire formats or container
identities. Renaming them would log every user out and orphan stored rows:

- auth cookie `axiom_token`, JWT/claim lookups
- localStorage keys `axiom_st`, `axiom_exp`, `axiom_remember`, `axiom:load-progress`
  and the `__axiomBootProgress` global
- internal job source value `"axiom"` and the `AXIOM_TTL_MINUTES` env var
- MongoDB database name `proofwright`
- docker-compose container names `axiom_mongo`, `axiom_backend`, `axiom_frontend`
- CSS animation/class names `axiom-letter`, `axiom-ring` (internal only)
- asset files still in use: `axiom(dark).png`, `axiom.png`, `axiom_bg.png`
  (abstract artwork with no wordmark), `why_axiom_dashboard.png`

## "Powered by" strip — the legal position

Shown at the bottom of the marketing site, listing the open-source stack with the
official Simple Icons marks in their brand colours:

- **Nominative / descriptive use only.** It states a true fact — these are the
  libraries and runtimes the product is built on — and links to each project.
- **No implied endorsement.** The strip carries: *"All product names, logos and
  brands are the property of their respective owners … No endorsement, sponsorship
  or affiliation is implied."*
- **Marks unaltered.** No recolouring beyond the official brand colour, no
  distortion, no use as our own logo.
- **Hosted providers (Groq, Adzuna, RapidAPI) are named in text, not with logos.**
  Their brand guidelines are stricter about logo use by non-partners; add logos only
  if you have written permission or a partnership that allows it.

This is the standard, low-risk pattern (same as "Built with Next.js" footers). It is
not legal advice — if the strip becomes prominent, have a lawyer glance at it.
