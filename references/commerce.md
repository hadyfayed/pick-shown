# Commerce (EN/AR)

For any storefront/catalog/checkout path. Scaffold: `scaffolds/commerce/`
(zero-dep). Gate: `tools/commerce_check.py <site-dir> [--json]`
(fixtures: `--fixtures`). Static checker floors are labelled FLOOR below;
everything else is a human decision recorded in DECISION-LOG — never
invented by the agent (prices, fees, windows, eligibility, provider).

Regulatory note: VAT/ZATCA/consumer rules change. Figures here are the
working defaults to verify against current ZATCA / Ministry of Commerce
guidance at intake; where unverified, ship `[PLACEHOLDER: …]` and label
UNVERIFIED, never a confident number.

## Human decisions
| Decision | Options / note |
|---|---|
| Catalog source of truth | CMS/ERP/PIM/API vs static `catalog.json`; who owns stock truth |
| Fulfilment | own warehouse, 3PL, dropship, pickup-only, mixed; cities served |
| Delivery promise | fee, free-above threshold, cut-off, slots, remote-area surcharge |
| Payment provider | gateway (mada/cards/Apple Pay/STC Pay) + BNPL provider(s); merchant account owner |
| BNPL on/off | Tabby/Tamara/etc. is a contract + eligibility flow, not a badge |
| Pricing policy | VAT-inclusive display (consumer default), rounding, price-match |
| Promotions | coupon rules, stacking, loyalty, trade-in, gift cards |
| Returns/warranty | window, condition, who pays return shipping, warranty agent |
| Account model | guest checkout always? OTP vs password; B2B accounts/VAT invoices |
| Arabic owner | named reviewer; digits (Western vs Arabic-Indic) per references/arabic.md |
| Platform | static scaffold vs Shopify/Salla/Zid/custom — intake picks, scaffold is floor |

## Catalog taxonomy
- Taxonomy is merchandising, not the org chart: category → subcategory →
  attribute facets (brand, size, colour, capacity, compatibility…).
  Depth ≤3 for shoppers; every product in exactly one primary category,
  collections/campaigns are overlays, not duplicate categories.
- Stable SKUs; variant = purchasable unit (own SKU, price, stock).
  Attributes typed (enum/number/boolean) so facets, filters and
  comparison share one source — free-text attributes cannot facet.
- Product record (schema: `scaffolds/commerce/catalog.schema.json`):
  `sku, name{en,ar}, brand, category, price{amountHalalas,currency:SAR,
  vatIncluded:true, compareAtHalalas?}, stock{status,qty?}, variants[],
  fulfilment{delivery,pickup}, media[], attributes{}, warrantyMonths?`.
  Money is integer halalas everywhere; floats never touch money.
- Media: own/licensed images only (see licence boundary), alt text EN+AR,
  reserved aspect ratio (CLS), colour-accurate for variants.
- Discontinued/out-of-stock stay reachable (SEO, orders, warranty) with
  status + alternatives, not 404. Price/stock changes are data deploys
  with audit, not template edits.

## Search, facets, sort
- Search covers name/brand/SKU/model in EN and AR (Arabic normalisation:
  ة/ه, ي/ى, diacritics, Arabic-Indic digits); typo tolerance; zero-result
  page offers categories + contact, never a dead end. Search-as-you-type
  is optional; a fast results page beats a clever dropdown.
- Facets: only attributes with ≥2 values in the current set; counts shown;
  selected facets are removable chips; facet state in URL (shareable,
  back-button safe); "in stock only" and price range are first-class.
  Mobile: filter drawer with apply/clear + result count, focus-trapped.
- Sort: relevance (default), price ↑/↓, newest, rating — labelled, stable,
  never silently sponsored-first; sponsored placements labelled as ads.
- Pagination or load-more with position preserved on back; result count
  always visible. Grid/list toggle only if it earns its keep.

## Product page
- Variant picker shows unavailable combinations as disabled-with-reason
  (out of stock in this size), not hidden; price/stock/media update per
  variant; deep-linkable variant in URL.
- Stock language is exact: in stock / low stock (only if true, with the
  threshold a human set) / out of stock / pre-order with date. Fake
  scarcity ("only 2 left!" invented) is a Floor violation in spirit —
  checker cannot see it, reviewer must.
- Fulfilment per product: delivery estimate by city, pickup store +
  ready-time, installation/assembly if offered, bulky-item constraints.
  Estimate = dispatch time + transit, stated as a range with cut-off
  ("order within …" only if the warehouse honours it).
- Specs table, compatibility, what's in the box, warranty, returns
  summary — on the product page, not buried in FAQ.

## Cart and checkout flow
- Cart: line edit (qty/variant/remove), save-for-later optional, promo
  code with explicit applied/rejected reason, totals always showing
  VAT-inclusive subtotal, delivery, discount, grand total (totals module:
  `scaffolds/commerce/assets/totals.js`, integer halalas, tested).
  Cart persists across sessions/devices for signed-in users; guest cart
  survives login merge without duplication.
- Checkout steps: contact → delivery/pickup → payment → review/confirm.
  Guest checkout offered; account creation after purchase, not a gate.
  Address: Saudi national address / short address where supported,
  city/district selects, map pin optional, phone +966 validation.
  Errors inline per field EN+AR, summary at top, values never wiped.
- No surprise costs after payment step: delivery, installation, COD fee
  (if any) all in the review total. Order confirmation shows order
  number, invoice access, delivery window, support channel.
- Abandoned-cart recovery only with consent basis recorded; no dark
  patterns (pre-ticked add-ons, hidden subscriptions, confirm-shaming).

## Delivery and pickup slots
- Methods: standard/express/same-day (only where truly served), pickup
  from store/branch with ready-time and ID requirement stated.
- Slots: date + window picker, capacity-aware (full slots disabled),
  cut-off times, Ramadan/Eid hours are data, not code. Slot choice
  re-validated at payment; if it filled, re-pick before charging.
- Fees: flat / by city / by weight / free-above threshold — one rule,
  shown on product, cart and checkout identically (single totals module).
  Remote-area surcharge disclosed before checkout, never after.
- Tracking: status timeline (placed→packed→shipped→out for delivery→
  delivered), courier name/tracking link, failed-delivery policy.

## Payments: mada, cards, STC Pay, BNPL
- Methods are provider contracts, not logos: a method may be advertised
  only with a named provider or `[PLACEHOLDER: payment provider …]`
  (checker Floor `commerce.payment-claim`). mada is the domestic debit
  scheme — support it for Saudi shoppers; cards Visa/Mastercard with
  3-D Secure; Apple Pay / STC Pay via the gateway/wallet integration.
- BNPL (Tabby, Tamara, …): advertising "4 interest-free payments"
  requires, adjacent to the claim: provider name, that eligibility and
  approval are the provider's decision, total payable, and fees/late-fee
  terms or a link to them (Floor `commerce.bnpl-terms`). Eligibility
  criteria (age, ID/residency, limits, order value range) are the
  provider's current terms — copy them from the provider at intake,
  never from memory or a competitor's site. BNPL split maths: equal
  instalments, remainder halalas on the first instalments, sum = total
  (`bnplSplit` in totals.js); the provider's schedule wins if different.
- Never store card data; hosted fields/redirect from the gateway (PCI
  scope stays with the provider). Payment failure states: retry without
  losing cart, no double-charge on refresh (idempotency key per order),
  pending/void/refund states visible in orders.
- COD if offered: fee, limit, areas — stated up front; fraud/return
  policy is a human decision.

## Pricing, VAT, ZATCA invoice data
- Consumer prices displayed VAT-inclusive (standard rate 15% — verify
  current rate/treatment per category; some supplies differ). Every
  price surface labels it: "incl. VAT" / "شامل ضريبة القيمة المضافة"
  (Floor `commerce.price-vat`). B2B/ex-VAT display only in a clearly
  labelled B2B context, never mixed on one page.
- VAT extraction from an inclusive total: net = total / 1.15, VAT =
  total − net, integer-halala rounding (totals.js `vatBreakdown`).
  Delivery/installation VAT treatment decided with the accountant and
  recorded; the module assumes all-inclusive 15% until told otherwise.
- Invoice data the system must be able to emit (ZATCA e-invoicing):
  seller legal name + VAT registration number + address, invoice
  number (sequential), issue date/time, buyer name/VAT number for B2B
  tax invoices, line items (description, qty, unit price, VAT rate,
  VAT amount), totals (ex-VAT, VAT, incl-VAT), payment method, and for
  simplified tax invoices the QR code; Phase-2 integration
  (clearance/reporting via ZATCA platform) is a provider/accountant
  integration decision — verify current phase/wave obligations for the
  merchant, do not hard-code deadlines from memory. Credit/debit notes
  for returns/refunds reference the original invoice.
- Commercial registration / e-commerce licence details (CR number,
  Maroof/trust marks where applicable) in footer per current Ministry
  of Commerce requirements — placeholder until the merchant supplies.

## Promotions, coupons, loyalty, trade-in, warranty
- Promo types: %/fixed coupon, free delivery, bundle/BOGOF, category
  sale, first-order. Rules explicit: validity window (timezone
  Asia/Riyadh), min spend, eligible categories, stacking (default: no
  stacking unless decided), per-user limits, discount shown per line
  for invoice/refund correctness. Compare-at ("was") prices only if
  genuinely previously charged — invented strikethrough is deceptive.
- Loyalty: earn/burn rates, expiry, tier rules, points liability owner;
  points balance and history in account; never expire silently.
- Trade-in: valuation flow, condition grading, pickup/inspection,
  credit applied as payment/discount with invoice treatment decided.
- Warranty: duration, provider (manufacturer/store/agent), claim path,
  what's excluded — per product where it differs, summarised on PDP
  and in orders. Extended warranty/protection plans are priced add-ons
  with terms adjacent, never pre-ticked.

## Account, orders, returns
- Account: profile, addresses, order history with status/invoice/
  reorder, returns initiation, wishlist, loyalty, notification prefs.
  OTP login common in KSA; password policy + recovery if passwords used.
  PDPL: consent, data export/deletion path, retention — human/legal
  decision, labelled UNVERIFIED until reviewed.
- Orders: status timeline, delivery slot, invoice download, support
  thread per order. Cancellation window before dispatch stated.
- Returns: policy page + PDP/cart summary (Floor `commerce.returns`):
  window, condition, excluded categories (hygiene, custom, digital),
  refund method/timing (original payment vs wallet), who pays return
  shipping, exchange vs refund, damaged/wrong-item path distinct from
  change-of-mind. Window length is the merchant's decision within
  current consumer-protection/e-commerce law — verify, don't copy a
  competitor's 14/30 days as if it were law.
- Support: channels + hours (incl. Ramadan), Arabic-first option,
  order-number-first contact flow.

## Performance and image CDN budgets
- Budgets (mobile, mid Android, 4G): LCP ≤2.5s, CLS ≤0.1, INP ≤200ms;
  product grid image ≤60KB thumb / ≤180KB PDP hero (AVIF/WebP, JPEG
  fallback), srcset by slot, CDN with immutable hashed assets, width/
  height or aspect-ratio reserved. JS ≤150KB gz for catalog/cart
  interactions (scaffold is zero-dep; framework choice must re-justify).
- Above-fold product image eager + fetchpriority, rest lazy; no
  carousel autoplay hero eating LCP. Fonts subset EN+AR, swap, preload
  only the primary face. Third-party tags (chat, pixels) budgeted and
  consent-gated; payment/BNPL widgets lazy-loaded at checkout/PDP need.
- Measure on real catalog data (100s of SKUs, long Arabic names), not
  the 3-product demo; pagination/virtualisation decision recorded.

## EN/AR parity
- Every EN route has an AR counterpart at `ar/…` with `lang="ar"
  dir="rtl"`, hreflang both ways (Floor `commerce.ar-parity`; also
  nav_check locale-parity). Catalog fields bilingual (`name{en,ar}`,
  attributes, alt text); untranslated = `[مؤقت: … — بانتظار مراجعة عربية أصيلة]`,
  never silent machine translation (references/arabic.md).
- Commerce glossary starter (reviewer confirms): cart سلة التسوق,
  checkout إتمام الشراء, delivery التوصيل, pickup الاستلام من الفرع,
  in stock متوفر, out of stock نفدت الكمية, incl. VAT شامل ضريبة
  القيمة المضافة, returns الإرجاع, warranty الضمان, instalments
  أقساط, free delivery توصيل مجاني. Numbers/prices: digit system is a
  market decision; currency SAR / ر.س consistent per locale.
- RTL logical properties only in CSS (margin-inline, inset-inline-end…);
  price/BNPL/cart drawer mirror; LTR islands for SKU/model/phone.
  Checkout forms fully Arabic incl. errors — test the AR checkout, not
  just the AR homepage.

## Licence boundary for recreates
Recreating a commerce reference (e.g. a Saudi electronics retailer) is a
capability proof, not a shippable clone: own copy, own/licensed product
images, own prices/stock (placeholder-labelled), no copied catalog text,
reviews, logos, trade dress, or BNPL/payment badges implying contracts
that don't exist. Product names/models are factual nominative use only.
A recreate that could be mistaken for the real store, or that takes real
orders/payments, is out of bounds. Mark recreates NOT FOR SHIPPING in
the project record (see references/recreate-loop.md).

## Floors (tools/commerce_check.py)
| Rule | Floor when |
|---|---|
| commerce.price-vat | a page shows prices with no VAT-inclusive label |
| commerce.bnpl-terms | BNPL advertised without eligibility + terms/fees note |
| commerce.delivery | no delivery/pickup info, or no fee/free/pickup detail |
| commerce.returns | no returns/refund/exchange policy mention |
| commerce.payment-claim | mada/cards/STC Pay/etc. promised with no provider/placeholder note |
| commerce.ar-parity | EN page without `ar/` counterpart (or AR page not lang=ar/dir=rtl) |
| commerce.product-schema | no catalog.json/Product JSON-LD, or required product fields missing |
| commerce.cart-checkout | no cart or no checkout surface |
Reflex (fix or record reason): commerce.search-facets, commerce.stock,
commerce.warranty. Checker is static HTML/JSON only — JS-rendered
catalog/checkout is UNVERIFIED here; verify in the browser harness.
