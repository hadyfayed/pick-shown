/* Pick Shown site behaviour: picker demo, compare drag, palette, filters, copy. */
(function () {
  "use strict";
  document.documentElement.classList.add("js");
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

  /* picker demo */
  var opts = $$(".opt");
  var none = $(".none-btn");
  var confirmBtn = $("#confirm-pick");
  var status = $("#pick-status");
  var log = $("#gate-log");
  var copy = window.PS_PICK || {};
  var picked = null;
  var confirmLabel = confirmBtn ? (confirmBtn.getAttribute("data-label") || confirmBtn.textContent) : "";

  function setPick(v, label) {
    picked = v;
    opts.forEach(function (o) {
      o.setAttribute("aria-pressed", String(o.getAttribute("data-pick") === v));
    });
    if (none) none.setAttribute("aria-pressed", String(v === "none"));
    if (confirmBtn) {
      confirmBtn.disabled = !v;
      confirmBtn.textContent = confirmLabel;
    }
    if (status) {
      status.textContent = v
        ? (copy.selected || "Selected: {label} — not committed until you confirm.").replace("{label}", label)
        : (copy.idle || "Nothing selected yet. The agent waits.");
    }
    if (log && v) {
      log.textContent = (copy.logPick || "gate: waiting for you\npick received: {label}\ncommit: blocked until Confirm\nrecommendation: labelled only, never pre-picked").replace("{label}", label);
    }
  }

  opts.forEach(function (o) {
    o.addEventListener("click", function () {
      var n = o.getAttribute("data-pick");
      var name = o.getAttribute("data-name") || "";
      setPick(n, (copy.option || "Option {n} · {name}").replace("{n}", n).replace("{name}", name));
    });
  });
  if (none) {
    none.addEventListener("click", function () {
      setPick("none", copy.none || "None of these");
    });
  }
  if (confirmBtn) {
    confirmBtn.addEventListener("click", function () {
      if (!picked) return;
      var label = picked === "none"
        ? (copy.none || "None of these")
        : (copy.optionShort || "Option {n}").replace("{n}", picked);
      if (status) {
        status.textContent = (copy.confirmed || "Confirmed: {label}. This page is a demo. The kit writes the pick file after install.").replace("{label}", label);
      }
      if (log) {
        log.textContent = (copy.logDone || "gate: human picked\npick: {label}\ndemo only · clone the kit for the real gate\nnext stage unlocks on your call").replace("{label}", label);
      }
      confirmBtn.textContent = copy.pickedAgain || "Picked — pick again to change";
    });
  }
  document.addEventListener("keydown", function (e) {
    if (e.target && e.target.matches && e.target.matches("input,textarea,select")) return;
    if (["1", "2", "3"].indexOf(e.key) !== -1 && opts.length) {
      var o = opts[+e.key - 1];
      if (o) o.click();
    }
  });

  /* compare slider — physical drag axis in both locales */
  var cmp = $(".compare");
  var range = $(".cmp-range");
  if (cmp && range) {
    var setSplit = function (v) { cmp.style.setProperty("--split", v + "%"); };
    range.addEventListener("input", function () { setSplit(range.value); });
    setSplit(range.value);
  }

  /* copy buttons: data-copy value, or sibling <code> */
  $$("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      var t = b.getAttribute("data-copy");
      if (!t) {
        var code = b.parentElement && b.parentElement.querySelector("code");
        t = code ? code.textContent : "";
      }
      var done = b.getAttribute("data-copied") || "Copied";
      var label = b.getAttribute("data-label") || b.textContent;
      var finish = function (ok) {
        b.textContent = ok ? done : (b.getAttribute("data-select") || "Select");
        setTimeout(function () { b.textContent = label; }, 1400);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(t).then(function () { finish(true); }).catch(function () { finish(false); });
      } else {
        finish(false);
      }
    });
  });

  /* command palette */
  var pal = $("#palette");
  var palInput = $("#pal-input");
  var palList = $("#pal-list");
  var pages = window.PS_PAGES || [];
  function renderPal(q) {
    if (!palList) return;
    q = (q || "").toLowerCase();
    var hits = pages.filter(function (p) {
      return (p.t + " " + p.h).toLowerCase().indexOf(q) !== -1;
    });
    palList.replaceChildren();
    if (!hits.length) {
      var empty = document.createElement("li");
      var span = document.createElement("span");
      span.className = "empty";
      span.textContent = copy.noMatch || "No match — try proof";
      empty.appendChild(span);
      palList.appendChild(empty);
      return;
    }
    hits.forEach(function (p) {
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.href = p.h;
      var title = document.createElement("span");
      title.textContent = p.t;
      var hint = document.createElement("span");
      hint.className = "hint";
      hint.textContent = p.h;
      a.appendChild(title);
      a.appendChild(hint);
      li.appendChild(a);
      palList.appendChild(li);
    });
  }
  function openPal() {
    if (!pal) return;
    pal.classList.add("open");
    pal.hidden = false;
    renderPal("");
    if (palInput) { palInput.value = ""; palInput.focus(); }
  }
  function closePal() {
    if (!pal) return;
    pal.classList.remove("open");
    pal.hidden = true;
  }
  $$("[data-open-palette]").forEach(function (b) {
    b.addEventListener("click", openPal);
  });
  if (pal) {
    pal.hidden = true;
    pal.addEventListener("click", function (e) { if (e.target === pal) closePal(); });
    if (palInput) palInput.addEventListener("input", function () { renderPal(palInput.value); });
  }
  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (pal && pal.classList.contains("open")) closePal();
      else openPal();
    }
    if (e.key === "Escape") closePal();
  });

  /* filter buttons */
  $$("[data-filter-group]").forEach(function (group) {
    var btns = $$(".fbtn", group);
    var targetSel = group.getAttribute("data-filter-group");
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        btns.forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
        var f = b.getAttribute("data-filter");
        $$(targetSel).forEach(function (el) {
          el.style.display = (f === "all" || el.getAttribute("data-cat") === f) ? "" : "none";
        });
        $$("[data-group-wrap]").forEach(function (w) {
          var any = $$("[data-cat]", w).some(function (el) { return el.style.display !== "none"; });
          w.style.display = any ? "" : "none";
        });
      });
    });
  });
})();
