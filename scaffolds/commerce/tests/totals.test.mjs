// node --test scaffolds/commerce/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { vatBreakdown, computeTotals, bnplSplit, formatSAR } from "../assets/totals.js";
import { filterProducts, sortProducts, facetCounts, renderProductCard } from "../assets/commerce.js";

test("VAT extraction: 115.00 incl = 100.00 net + 15.00 VAT", () => {
  assert.deepEqual(vatBreakdown(11500), { netHalalas: 10000, vatHalalas: 1500, vatRateBps: 1500 });
  const odd = vatBreakdown(9999);
  assert.equal(odd.netHalalas + odd.vatHalalas, 9999);
  assert.equal(vatBreakdown(0).vatHalalas, 0);
});

test("totals: subtotal, percent promo with cap, delivery fee", () => {
  const t = computeTotals({
    items: [{ unitPriceHalalas: 10000, qty: 2 }, { unitPriceHalalas: 5000, qty: 1 }],
    promo: { type: "percent", bps: 1000, capHalalas: 2000 }, // 10% of 25000=2500, capped
    delivery: { method: "delivery", feeHalalas: 2500, freeAboveHalalas: 30000 },
  });
  assert.equal(t.subtotalHalalas, 25000);
  assert.equal(t.discountHalalas, 2000);
  assert.equal(t.deliveryFeeHalalas, 2500);
  assert.equal(t.totalHalalas, 25500);
  assert.equal(t.netHalalas + t.vatHalalas, 25500);
  assert.equal(t.itemCount, 3);
});

test("free delivery at exactly the threshold; pickup always free", () => {
  const at = computeTotals({
    items: [{ unitPriceHalalas: 30000, qty: 1 }],
    delivery: { method: "delivery", feeHalalas: 2500, freeAboveHalalas: 30000 },
  });
  assert.equal(at.deliveryFeeHalalas, 0);
  const below = computeTotals({
    items: [{ unitPriceHalalas: 29999, qty: 1 }],
    delivery: { method: "delivery", feeHalalas: 2500, freeAboveHalalas: 30000 },
  });
  assert.equal(below.deliveryFeeHalalas, 2500);
  const pickup = computeTotals({
    items: [{ unitPriceHalalas: 100, qty: 1 }],
    delivery: { method: "pickup", feeHalalas: 2500 },
  });
  assert.equal(pickup.deliveryFeeHalalas, 0);
  assert.equal(computeTotals({ items: [], delivery: { feeHalalas: 2500 } }).totalHalalas, 0);
});

test("fixed promo never exceeds subtotal", () => {
  const t = computeTotals({
    items: [{ unitPriceHalalas: 1000, qty: 1 }],
    promo: { type: "fixed", amountHalalas: 5000 },
    delivery: { method: "pickup" },
  });
  assert.equal(t.discountHalalas, 1000);
  assert.equal(t.totalHalalas, 0);
});

test("BNPL split sums to total, remainder first", () => {
  assert.deepEqual(bnplSplit(10000, 4), [2500, 2500, 2500, 2500]);
  assert.deepEqual(bnplSplit(10001, 4), [2501, 2500, 2500, 2500]);
  assert.equal(bnplSplit(9999, 4).reduce((a, b) => a + b, 0), 9999);
});

test("invalid money/qty rejected, no floats", () => {
  assert.throws(() => computeTotals({ items: [{ unitPriceHalalas: 10.5, qty: 1 }] }), TypeError);
  assert.throws(() => computeTotals({ items: [{ unitPriceHalalas: 100, qty: 0 }] }), TypeError);
  assert.throws(() => bnplSplit(-1), TypeError);
  assert.throws(() => vatBreakdown(100, -5), TypeError);
});

test("formatSAR is display-only SAR", () => {
  assert.match(formatSAR(11500, "en-SA"), /115/);
  assert.match(formatSAR(11500, "en-SA"), /SAR/);
});

const CATALOG = [
  { sku: "A1", name: { en: "Wireless Headphones", ar: "سماعات لاسلكية" }, brand: "Acme",
    category: "audio", price: { amountHalalas: 29900 }, stock: { status: "in_stock" } },
  { sku: "B2", name: { en: "Wired Earbuds", ar: "سماعات سلكية" }, brand: "Acme",
    category: "audio", price: { amountHalalas: 4900 }, stock: { status: "out_of_stock" } },
  { sku: "C3", name: { en: "Phone Case", ar: "غطاء هاتف" }, brand: "Beta",
    category: "accessories", price: { amountHalalas: 7900 }, stock: { status: "low_stock" } },
];

test("facets/search/sort pure helpers", () => {
  assert.deepEqual(filterProducts(CATALOG, { query: "سماعات" }).map(p => p.sku), ["A1", "B2"]);
  assert.deepEqual(filterProducts(CATALOG, { inStockOnly: true }).map(p => p.sku), ["A1", "C3"]);
  assert.deepEqual(filterProducts(CATALOG, { category: "audio", maxPriceHalalas: 10000 }).map(p => p.sku), ["B2"]);
  assert.deepEqual(sortProducts(CATALOG, "price-asc").map(p => p.sku), ["B2", "C3", "A1"]);
  assert.deepEqual(facetCounts(CATALOG, "category"), { audio: 2, accessories: 1 });
});

test("product card carries VAT label, stock, BNPL terms; escapes HTML", () => {
  const html = renderProductCard({ ...CATALOG[0], name: { en: "<b>x</b>", ar: "س" } }, "en");
  assert.match(html, /incl\. VAT/);
  assert.match(html, /In stock/);
  assert.match(html, /eligibility/i);
  assert.doesNotMatch(html, /<b>x<\/b>/);
  const ar = renderProductCard(CATALOG[1], "ar");
  assert.match(ar, /شامل ضريبة القيمة المضافة/);
  assert.match(ar, /نفدت الكمية/);
});
