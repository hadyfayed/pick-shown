# Commerce scaffold (zero-dependency, Saudi EN/AR)

System + human decisions + floors: `references/commerce.md`.
This is the floor, not a store: no real catalog, payments, orders or
accounts exist until intake picks platform/provider and the merchant
supplies facts. Every demo fact is `[PLACEHOLDER: …]` in the artefact.

## Contents
| Path | What |
|---|---|
| `index.html` / `ar/index.html` | Shop + checkout-steps demo, EN/AR parity, hreflang, RTL |
| `catalog.json` | Example catalog (fictional, placeholder-labelled) |
| `catalog.schema.json` | Product schema: SKU, name{en,ar}, price halalas VAT-incl., stock, variants, fulfilment |
| `assets/totals.js` | Money module: VAT extraction, promo, delivery/pickup fees, BNPL split, `formatSAR` — integer halalas |
| `assets/commerce.js` | Components: product card, price/BNPL (terms adjacent), stock/fulfilment, facets/search/sort, cart drawer, checkout steps |
| `assets/commerce.css` | Logical properties only — RTL mirrors without overrides |
| `tests/totals.test.mjs` | Totals + component-helper tests |

## Run / verify
```sh
node --test 'scaffolds/commerce/tests/*.test.mjs'
python3 tools/commerce_check.py scaffolds/commerce
python3 -m http.server -d scaffolds/commerce 8000   # then / and /ar/
```
(`fetch(catalog.json)` needs http, not file://.)

## Wiring a real store (intake decisions, commerce.md)
1. Replace `catalog.json` with the merchant's catalog source of truth
   (CMS/ERP/API) keeping the schema; stock truth has a named owner.
2. Delivery fee/threshold in `commerce.js initCommerce` and both HTML
   pages are placeholders — set once from the merchant policy, ideally
   injected from one config so PDP/cart/checkout cannot drift.
3. Payment/BNPL names stay placeholder-labelled until gateway + BNPL
   contracts exist; eligibility/fees copy comes from the provider.
4. Arabic is UNVERIFIED until a named reviewer signs; checkout errors,
   emails and invoices need the same AR pass as the storefront.
5. ZATCA invoice emission, accounts/orders/returns backends, PDPL and
   platform choice (static vs Salla/Zid/Shopify/custom) are separate
   intake decisions — this scaffold deliberately fakes none of them.
