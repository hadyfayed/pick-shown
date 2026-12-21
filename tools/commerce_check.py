#!/usr/bin/env python3
"""Commerce gate: Saudi bilingual storefront floors (kit-original, stdlib).

Patterns: references/commerce.md; scaffold: scaffolds/commerce/.
  commerce.price-vat      FLOOR page shows prices, no VAT-inclusive label
  commerce.bnpl-terms     FLOOR BNPL advertised without eligibility +
                                terms/fees note adjacent in site copy
  commerce.delivery       FLOOR no delivery/pickup info, or no
                                fee/free-threshold/pickup detail
  commerce.returns        FLOOR no returns/refund/exchange mention
  commerce.payment-claim  FLOOR mada/cards/STC Pay/etc. promised with no
                                provider or [PLACEHOLDER: payment…]/[مؤقت: مزود الدفع…] note
  commerce.ar-parity      FLOOR EN page lacks ar/ counterpart (or v.v.),
                                or AR page not lang="ar" dir="rtl"
  commerce.product-schema FLOOR no catalog.json / Product JSON-LD, or a
                                product misses sku/name{en,ar}/price
                                {amountHalalas,SAR,vatIncluded}/stock/
                                variants/fulfilment
  commerce.cart-checkout  FLOOR no cart surface or no checkout surface
  commerce.search-facets  REFLEX no search/filter/sort surface
  commerce.stock          REFLEX no stock/availability language
  commerce.warranty       REFLEX no warranty mention

Static HTML/JSON only: JS-rendered catalog/checkout copy is invisible
here (label UNVERIFIED, verify in browser harness). A page "shows
prices" via SAR/ر.س/﷼, data-price*, or a price class.
Usage: commerce_check.py <site-dir> [--json] | commerce_check.py --fixtures
Exit 1 on FLOOR findings, 2 on usage/missing dir.
"""
import json, re, sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PRICE = re.compile(r"\bSAR\b|ر\.س|﷼|data-price|class=\"[^\"]*\bprice\b", re.I)
VAT_LABEL = re.compile(r"incl\.?\s*vat|vat\s+included|including\s+vat|"
                       r"شامل[ة]?\s+(?:ضريبة|الضريبة)|شاملة الضريبة", re.I)
BNPL = re.compile(r"tabby|tamara|\bbnpl\b|buy now,? pay later|interest-free|"
                  r"تابي|تمارا|تقسيط|أقساط|قسّط|ادفع لاحق", re.I)
BNPL_ELIG = re.compile(r"eligib|subject to (?:provider )?(?:approval|eligibility)|"
                       r"أهلية|موافقة (?:مزود|المزود)", re.I)
BNPL_TERMS = re.compile(r"terms|late fees?|fees may apply|شروط|رسوم", re.I)
DELIVERY = re.compile(r"delivery|shipping|توصيل|شحن|الاستلام", re.I)
DELIVERY_DETAIL = re.compile(r"delivery fee|free delivery|free shipping|pickup|"
                             r"رسوم التوصيل|توصيل مجاني|الاستلام من", re.I)
RETURNS = re.compile(r"returns?|refund|exchange|إرجاع|استرداد|استبدال", re.I)
PAYMENT = re.compile(r"\bmada\b|stc\s*pay|apple\s*pay|\bvisa\b|mastercard|مدى", re.I)
PAYMENT_NOTE = re.compile(r"payment provider|powered by|via \[placeholder|"
                          r"\[placeholder[^\]]*payment|مزود (?:الدفع|خدمة الدفع)|"
                          r"\[(?:placeholder|مؤقت)[^\]]*مزود", re.I)
CART = re.compile(r"\bcart\b|\bbasket\b|سلة", re.I)
CHECKOUT = re.compile(r"checkout|إتمام الشراء|إتمام الطلب", re.I)
SEARCH = re.compile(r"type=\"search\"|data-commerce-search|filter|facet|sort|"
                    r"بحث|التصفية|الترتيب", re.I)
STOCK = re.compile(r"in stock|out of stock|low stock|availability|"
                   r"متوفر|نفدت الكمية|كمية محدودة", re.I)
WARRANTY = re.compile(r"warranty|الضمان|ضمان", re.I)
STOCK_STATUSES = {"in_stock", "low_stock", "out_of_stock", "preorder"}


def _catalog_findings(site, add):
    catalogs = sorted(site.rglob("catalog.json"))
    jsonld = []
    for page in sorted(site.rglob("*.html")):
        text = page.read_text(errors="ignore")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                text, re.S | re.I):
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            for node in data if isinstance(data, list) else [data]:
                if isinstance(node, dict) and node.get("@type") == "Product":
                    jsonld.append((page, node))
    if not catalogs and not jsonld:
        add("FLOOR", "commerce.product-schema",
            "no catalog.json or Product JSON-LD — product data is not "
            "machine-readable (schema: scaffolds/commerce/catalog.schema.json)", ".")
        return
    for cat in catalogs:
        rel = str(cat.relative_to(site))
        try:
            data = json.loads(cat.read_text(errors="ignore"))
        except json.JSONDecodeError as e:
            add("FLOOR", "commerce.product-schema", f"catalog.json is not valid JSON: {e}", rel)
            continue
        products = data.get("products")
        if not isinstance(products, list) or not products:
            add("FLOOR", "commerce.product-schema", "catalog.json has no products[]", rel)
            continue
        for p in products:
            sku = p.get("sku") or "<no sku>"
            missing = []
            if not p.get("sku"):
                missing.append("sku")
            name = p.get("name") or {}
            if not name.get("en") or not name.get("ar"):
                missing.append("name{en,ar}")
            if not p.get("category"):
                missing.append("category")
            price = p.get("price") or {}
            amt = price.get("amountHalalas")
            if not isinstance(amt, int) or isinstance(amt, bool) or amt < 0:
                missing.append("price.amountHalalas (integer halalas)")
            if price.get("currency") != "SAR":
                missing.append("price.currency=SAR")
            if price.get("vatIncluded") is not True:
                missing.append("price.vatIncluded=true")
            if (p.get("stock") or {}).get("status") not in STOCK_STATUSES:
                missing.append("stock.status")
            if not isinstance(p.get("variants"), list):
                missing.append("variants[]")
            fulfil = p.get("fulfilment") or {}
            if not isinstance(fulfil.get("delivery"), bool) or \
                    not isinstance(fulfil.get("pickup"), bool):
                missing.append("fulfilment{delivery,pickup}")
            if missing:
                add("FLOOR", "commerce.product-schema",
                    f"product {sku} missing {', '.join(missing)}", rel)
    for page, node in jsonld:
        offers = node.get("offers") or {}
        missing = [k for k, ok in [
            ("name", bool(node.get("name"))),
            ("offers.price", offers.get("price") is not None),
            ("offers.priceCurrency=SAR", offers.get("priceCurrency") == "SAR"),
            ("offers.availability", bool(offers.get("availability")))] if not ok]
        if missing:
            add("FLOOR", "commerce.product-schema",
                f"Product JSON-LD missing {', '.join(missing)}",
                str(page.relative_to(site)))


def check(site_dir):
    site = Path(site_dir)
    out = []

    def add(sev, rule, msg, file):
        out.append({"severity": sev, "rule": rule, "message": msg, "file": file})

    pages = sorted(p.relative_to(site).as_posix() for p in site.rglob("*.html"))
    texts = {rel: (site / rel).read_text(errors="ignore") for rel in pages}
    # JS components render price/stock copy too — count them as site copy
    # for presence checks, but per-page price/VAT stays HTML-only.
    js_text = "\n".join(p.read_text(errors="ignore")
                        for p in sorted(site.rglob("*.js")))
    site_text = "\n".join(texts.values()) + "\n" + js_text

    for rel, text in texts.items():
        if PRICE.search(text) and not VAT_LABEL.search(text):
            add("FLOOR", "commerce.price-vat",
                "page shows prices with no VAT-inclusive label "
                "(incl. VAT / شامل ضريبة القيمة المضافة)", rel)

    if BNPL.search(site_text) and not (BNPL_ELIG.search(site_text)
                                       and BNPL_TERMS.search(site_text)):
        add("FLOOR", "commerce.bnpl-terms",
            "BNPL/instalments advertised without eligibility + terms/fees "
            "note (provider decides approval; state total and fees)", ".")
    if not DELIVERY.search(site_text):
        add("FLOOR", "commerce.delivery", "no delivery/pickup information", ".")
    elif not DELIVERY_DETAIL.search(site_text):
        add("FLOOR", "commerce.delivery",
            "delivery mentioned with no fee / free-delivery threshold / "
            "pickup detail", ".")
    if not RETURNS.search(site_text):
        add("FLOOR", "commerce.returns",
            "no returns/refund/exchange policy mention", ".")
    if PAYMENT.search(site_text) and not PAYMENT_NOTE.search(site_text):
        add("FLOOR", "commerce.payment-claim",
            "payment method promised with no provider or "
            "[PLACEHOLDER: payment provider …]/[مؤقت: مزود الدفع …] note", ".")
    if not CART.search(site_text):
        add("FLOOR", "commerce.cart-checkout", "no cart surface", ".")
    if not CHECKOUT.search(site_text):
        add("FLOOR", "commerce.cart-checkout", "no checkout surface", ".")
    if not SEARCH.search(site_text):
        add("REFLEX", "commerce.search-facets", "no search/filter/sort surface", ".")
    if not STOCK.search(site_text):
        add("REFLEX", "commerce.stock", "no stock/availability language", ".")
    if not WARRANTY.search(site_text):
        add("REFLEX", "commerce.warranty", "no warranty mention", ".")

    en_pages = [r for r in pages if not r.startswith("ar/")]
    ar_pages = [r for r in pages if r.startswith("ar/")]
    if en_pages and not ar_pages:
        add("FLOOR", "commerce.ar-parity",
            "no ar/ locale — Saudi storefront is EN/AR (references/commerce.md)", ".")
    for rel in en_pages:
        if ar_pages and "ar/" + rel not in pages:
            add("FLOOR", "commerce.ar-parity",
                f"EN page has no Arabic counterpart (ar/{rel})", rel)
    for rel in ar_pages:
        if rel[3:] not in pages:
            add("FLOOR", "commerce.ar-parity",
                f"AR page has no EN counterpart ({rel[3:]})", rel)
        if 'lang="ar"' not in texts[rel] or 'dir="rtl"' not in texts[rel]:
            add("FLOOR", "commerce.ar-parity",
                'AR page lacks lang="ar" dir="rtl"', rel)

    _catalog_findings(site, add)
    return out


def fixtures():
    base = KIT / "tools/fixtures/commerce"
    good, bad = check(base / "good"), check(base / "bad")
    scaffold = check(KIT / "scaffolds/commerce")
    ok = True
    for label, findings in [("good", good), ("scaffold", scaffold)]:
        floors = [f for f in findings if f["severity"] == "FLOOR"]
        print(f"commerce fixtures {label}: {len(floors)} floor, "
              f"{len(findings) - len(floors)} reflex")
        for f in findings:
            print(f"  {f['severity']} {f['rule']}: {f['message']} ({f['file']})")
        ok = ok and not floors
    want = {"commerce.price-vat", "commerce.bnpl-terms", "commerce.delivery",
            "commerce.returns", "commerce.payment-claim", "commerce.ar-parity",
            "commerce.product-schema", "commerce.cart-checkout"}
    got = {f["rule"] for f in bad if f["severity"] == "FLOOR"}
    print(f"commerce fixtures bad: floor rules {sorted(got)}")
    for f in bad:
        print(f"  {f['severity']} {f['rule']}: {f['message']} ({f['file']})")
    if not want <= got:
        print(f"  MISSING expected floor rules: {sorted(want - got)}")
        ok = False
    print("commerce fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    if "--fixtures" in args:
        return fixtures()
    if not args or any(not Path(a).is_dir() for a in args):
        print(__doc__)
        return 2
    findings = []
    for a in args:
        findings += check(a)
    if "--json" in sys.argv:
        print(json.dumps(findings, ensure_ascii=False))
    else:
        for f in findings:
            print(f"{f['severity']} {f['rule']} {f['file']}: {f['message']}")
        fl = sum(1 for f in findings if f["severity"] == "FLOOR")
        print(f"commerce_check: {fl} floor, {len(findings) - fl} reflex")
    return 1 if any(f["severity"] == "FLOOR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
