// Commerce components — zero-dep, RTL-safe (logical CSS in commerce.css).
// Pure helpers are node-testable; DOM wiring is guarded. Money via totals.js.
// Strings EN/AR by locale arg / document.lang. Arabic copy is placeholder-
// grade until a named reviewer signs (references/arabic.md, commerce.md).
import { bnplSplit, computeTotals, formatSAR } from "./totals.js";

export const STR = {
  en: { inclVat: "incl. VAT", inStock: "In stock", lowStock: "Low stock",
    outOfStock: "Out of stock", preorder: "Pre-order", addToCart: "Add to cart",
    delivery: "Delivery", pickup: "Pickup from branch", free: "Free",
    bnpl: (n, amt) => `or ${n} payments of ${amt} — subject to provider eligibility and approval; terms and late fees may apply.`,
    cart: "Cart", checkout: "Checkout", search: "Search products", filters: "Filters" },
  ar: { inclVat: "شامل ضريبة القيمة المضافة", inStock: "متوفر", lowStock: "كمية محدودة",
    outOfStock: "نفدت الكمية", preorder: "طلب مسبق", addToCart: "أضف إلى سلة التسوق",
    delivery: "التوصيل", pickup: "الاستلام من الفرع", free: "مجاني",
    bnpl: (n, amt) => `أو ${n} أقساط بقيمة ${amt} — تخضع لأهلية وموافقة مزود خدمة التقسيط؛ قد تنطبق شروط ورسوم تأخير.`,
    cart: "سلة التسوق", checkout: "إتمام الشراء", search: "بحث في المنتجات", filters: "التصفية" },
};
const esc = s => String(s).replace(/[&<>"']/g,
  c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const t = locale => STR[locale] ?? STR.en;

export function stockLabel(status, locale = "en") {
  return { in_stock: t(locale).inStock, low_stock: t(locale).lowStock,
    out_of_stock: t(locale).outOfStock, preorder: t(locale).preorder }[status] ?? status;
}

/** Price + VAT label + BNPL line (terms adjacent to claim, always). */
export function priceHTML(product, locale = "en", { bnplParts = 4 } = {}) {
  const { amountHalalas, compareAtHalalas } = product.price;
  const loc = locale === "ar" ? "ar-SA" : "en-SA";
  const was = compareAtHalalas > amountHalalas
    ? `<s class="c-price-was">${formatSAR(compareAtHalalas, loc)}</s> ` : "";
  const first = bnplSplit(amountHalalas, bnplParts)[0];
  return `<p class="c-price" data-price-halalas="${amountHalalas}">${was}` +
    `<strong>${formatSAR(amountHalalas, loc)}</strong> ` +
    `<span class="c-vat">${t(locale).inclVat}</span></p>` +
    `<p class="c-bnpl">${esc(t(locale).bnpl(bnplParts, formatSAR(first, loc)))}</p>`;
}

export function fulfilmentHTML(product, locale = "en") {
  const f = product.fulfilment ?? {};
  const bits = [];
  if (f.delivery) bits.push(t(locale).delivery +
    (f.deliveryDays ? ` ${f.deliveryDays[0]}–${f.deliveryDays[1]}d` : ""));
  if (f.pickup) bits.push(t(locale).pickup);
  return bits.length ? `<p class="c-fulfilment">${esc(bits.join(" · "))}</p>` : "";
}

export function renderProductCard(product, locale = "en") {
  const name = product.name?.[locale] ?? product.name?.en ?? product.sku;
  const out = product.stock?.status === "out_of_stock";
  return `<article class="c-card" data-sku="${esc(product.sku)}">` +
    `<h3 class="c-card-name">${esc(name)}</h3>` +
    `<p class="c-stock c-stock--${esc(product.stock?.status ?? "")}">` +
    `${esc(stockLabel(product.stock?.status, locale))}</p>` +
    priceHTML(product, locale) + fulfilmentHTML(product, locale) +
    `<button class="c-add" data-add-to-cart="${esc(product.sku)}"${out ? " disabled" : ""}>` +
    `${esc(t(locale).addToCart)}</button></article>`;
}

/** Facet/search filtering. Query matches EN+AR name, brand, SKU. */
export function filterProducts(products, { query = "", category = null, brand = null,
    maxPriceHalalas = null, inStockOnly = false } = {}) {
  const q = query.trim().toLowerCase();
  return products.filter(p =>
    (!category || p.category === category || p.category?.startsWith(category + "/")) &&
    (!brand || p.brand === brand) &&
    (maxPriceHalalas == null || p.price.amountHalalas <= maxPriceHalalas) &&
    (!inStockOnly || p.stock?.status !== "out_of_stock") &&
    (!q || [p.name?.en, p.name?.ar, p.brand, p.sku]
      .some(s => s?.toLowerCase().includes(q))));
}

export function sortProducts(products, by = "relevance") {
  const out = [...products];
  if (by === "price-asc") out.sort((a, b) => a.price.amountHalalas - b.price.amountHalalas);
  else if (by === "price-desc") out.sort((a, b) => b.price.amountHalalas - a.price.amountHalalas);
  else if (by === "name") out.sort((a, b) => (a.name?.en ?? "").localeCompare(b.name?.en ?? ""));
  return out; // relevance = catalog order until a ranking decision exists
}

export function facetCounts(products, key) {
  const counts = {};
  for (const p of products) if (p[key] != null) counts[p[key]] = (counts[p[key]] ?? 0) + 1;
  return counts;
}

/** Facets markup: category checkboxes with counts + in-stock toggle. */
export function facetsHTML(products, locale = "en") {
  const cats = facetCounts(products, "category");
  const items = Object.entries(cats).map(([c, n]) =>
    `<label><input type="checkbox" data-facet-category="${esc(c)}"> ${esc(c)} (${n})</label>`).join("");
  return `<form class="c-facets" aria-label="${esc(t(locale).filters)}">` +
    `<label>${esc(t(locale).search)} <input type="search" data-commerce-search></label>` +
    items +
    `<label><input type="checkbox" data-facet-instock> ${esc(t(locale).inStock)}</label></form>`;
}

/** Cart drawer + checkout steps markup (behaviour in initCommerce). */
export function cartDrawerHTML(locale = "en") {
  return `<div class="c-drawer" data-cart-drawer hidden role="dialog" aria-modal="true" ` +
    `aria-label="${esc(t(locale).cart)}"><h2>${esc(t(locale).cart)}</h2>` +
    `<ul class="c-cart-lines" data-cart-lines></ul>` +
    `<p class="c-cart-total" data-cart-total></p>` +
    `<a class="c-checkout-btn" href="#checkout">${esc(t(locale).checkout)}</a></div>`;
}

export function checkoutStepsHTML(locale = "en") {
  const steps = locale === "ar"
    ? ["بيانات التواصل", "التوصيل أو الاستلام", "الدفع", "مراجعة الطلب"]
    : ["Contact", "Delivery or pickup", "Payment", "Review order"];
  return `<ol class="c-steps" data-checkout-steps>` + steps.map((s, i) =>
    `<li${i === 0 ? ' aria-current="step"' : ""}>${esc(s)}</li>`).join("") + `</ol>`;
}

/** Browser wiring: grid render, search/facets, cart drawer, totals. */
export function initCommerce({ catalogUrl = "catalog.json" } = {}) {
  if (typeof document === "undefined") return;
  const locale = document.documentElement.lang === "ar" ? "ar" : "en";
  const grid = document.querySelector("[data-product-grid]");
  const drawer = document.querySelector("[data-cart-drawer]");
  const cart = new Map(); // sku -> {product, qty}
  const renderTotal = () => {
    const el = document.querySelector("[data-cart-total]");
    if (!el) return;
    const totals = computeTotals({
      items: [...cart.values()].map(({ product, qty }) =>
        ({ unitPriceHalalas: product.price.amountHalalas, qty })),
      delivery: { method: "delivery", feeHalalas: 2500, freeAboveHalalas: 20000 },
    }); // [PLACEHOLDER: delivery fee/threshold — merchant decision]
    el.textContent = `${formatSAR(totals.totalHalalas, locale === "ar" ? "ar-SA" : "en-SA")} ${t(locale).inclVat}`;
  };
  document.querySelector("[data-cart-toggle]")?.addEventListener("click", e => {
    const open = drawer.hidden;
    drawer.hidden = !open;
    e.currentTarget.setAttribute("aria-expanded", String(open));
    if (open) drawer.querySelector("a,button")?.focus();
  });
  fetch(catalogUrl).then(r => r.json()).then(({ products }) => {
    const state = { query: "", inStockOnly: false, sort: "relevance" };
    const draw = () => {
      if (grid) grid.innerHTML = sortProducts(filterProducts(products, state), state.sort)
        .map(p => renderProductCard(p, locale)).join("");
    };
    draw();
    document.addEventListener("input", e => {
      if (e.target.matches("[data-commerce-search]")) state.query = e.target.value;
      else if (e.target.matches("[data-facet-instock]")) state.inStockOnly = e.target.checked;
      else if (e.target.matches("[data-commerce-sort]")) state.sort = e.target.value;
      else return;
      draw();
    });
    grid?.addEventListener("click", e => {
      const sku = e.target.dataset?.addToCart;
      if (!sku) return;
      const product = products.find(p => p.sku === sku);
      const line = cart.get(sku) ?? { product, qty: 0 };
      line.qty += 1; cart.set(sku, line);
      document.querySelector("[data-cart-count]").textContent =
        String([...cart.values()].reduce((n, l) => n + l.qty, 0));
      renderTotal();
    });
  }).catch(() => { if (grid) grid.textContent = "[PLACEHOLDER: catalog failed to load]"; });
}
