// Commerce totals — integer halalas only, zero dependencies.
// All consumer prices VAT-inclusive; default Saudi standard rate 15%
// (1500 bps) — verify current rate/treatment per category at intake
// (references/commerce.md). Delivery assumed VAT-inclusive too until
// the merchant's accountant decides otherwise; record that decision.

function assertHalalas(name, v) {
  if (!Number.isInteger(v) || v < 0)
    throw new TypeError(`${name} must be a non-negative integer (halalas), got ${v}`);
}

/** Split a VAT-inclusive amount into net + VAT. net+vat === amount. */
export function vatBreakdown(inclusiveHalalas, vatRateBps = 1500) {
  assertHalalas("inclusiveHalalas", inclusiveHalalas);
  if (!Number.isInteger(vatRateBps) || vatRateBps < 0)
    throw new TypeError(`vatRateBps must be a non-negative integer, got ${vatRateBps}`);
  const netHalalas = Math.round((inclusiveHalalas * 10000) / (10000 + vatRateBps));
  return { netHalalas, vatHalalas: inclusiveHalalas - netHalalas, vatRateBps };
}

/**
 * Cart totals.
 * items: [{unitPriceHalalas, qty}]  (unit price VAT-inclusive)
 * promo: null | {type:"percent", bps, capHalalas?} | {type:"fixed", amountHalalas}
 * delivery: {method:"delivery"|"pickup", feeHalalas, freeAboveHalalas?}
 * Free-delivery threshold compares the discounted subtotal.
 */
export function computeTotals({ items = [], promo = null, delivery = {}, vatRateBps = 1500 } = {}) {
  let subtotalHalalas = 0;
  for (const [i, it] of items.entries()) {
    assertHalalas(`items[${i}].unitPriceHalalas`, it.unitPriceHalalas);
    if (!Number.isInteger(it.qty) || it.qty < 1)
      throw new TypeError(`items[${i}].qty must be a positive integer, got ${it.qty}`);
    subtotalHalalas += it.unitPriceHalalas * it.qty;
  }

  let discountHalalas = 0;
  if (promo) {
    if (promo.type === "percent") {
      if (!Number.isInteger(promo.bps) || promo.bps < 0 || promo.bps > 10000)
        throw new TypeError(`promo.bps must be an integer 0..10000, got ${promo.bps}`);
      discountHalalas = Math.floor((subtotalHalalas * promo.bps) / 10000);
      if (promo.capHalalas != null) {
        assertHalalas("promo.capHalalas", promo.capHalalas);
        discountHalalas = Math.min(discountHalalas, promo.capHalalas);
      }
    } else if (promo.type === "fixed") {
      assertHalalas("promo.amountHalalas", promo.amountHalalas);
      discountHalalas = promo.amountHalalas;
    } else {
      throw new TypeError(`unknown promo.type ${promo.type}`);
    }
    discountHalalas = Math.min(discountHalalas, subtotalHalalas);
  }
  const discountedSubtotalHalalas = subtotalHalalas - discountHalalas;

  const method = delivery.method ?? "delivery";
  if (method !== "delivery" && method !== "pickup")
    throw new TypeError(`delivery.method must be delivery|pickup, got ${method}`);
  let deliveryFeeHalalas = 0;
  if (method === "delivery" && items.length > 0) {
    assertHalalas("delivery.feeHalalas", delivery.feeHalalas ?? 0);
    deliveryFeeHalalas = delivery.feeHalalas ?? 0;
    if (delivery.freeAboveHalalas != null) {
      assertHalalas("delivery.freeAboveHalalas", delivery.freeAboveHalalas);
      if (discountedSubtotalHalalas >= delivery.freeAboveHalalas) deliveryFeeHalalas = 0;
    }
  }

  const totalHalalas = discountedSubtotalHalalas + deliveryFeeHalalas;
  const { netHalalas, vatHalalas } = vatBreakdown(totalHalalas, vatRateBps);
  return {
    subtotalHalalas, discountHalalas, discountedSubtotalHalalas,
    deliveryMethod: method, deliveryFeeHalalas,
    totalHalalas, netHalalas, vatHalalas, vatRateBps,
    itemCount: items.reduce((n, it) => n + it.qty, 0),
  };
}

/**
 * Equal BNPL instalments; remainder halalas go on the earliest parts.
 * Sum always equals total. Provider schedule wins if it differs —
 * eligibility/approval/fees are the provider's terms, not this maths.
 */
export function bnplSplit(totalHalalas, parts = 4) {
  assertHalalas("totalHalalas", totalHalalas);
  if (!Number.isInteger(parts) || parts < 1)
    throw new TypeError(`parts must be a positive integer, got ${parts}`);
  const base = Math.floor(totalHalalas / parts);
  const remainder = totalHalalas - base * parts;
  return Array.from({ length: parts }, (_, i) => base + (i < remainder ? 1 : 0));
}

/** Display only — never parse this back into money. */
export function formatSAR(halalas, locale = "en-SA") {
  assertHalalas("halalas", halalas);
  return new Intl.NumberFormat(locale, { style: "currency", currency: "SAR" })
    .format(halalas / 100);
}
