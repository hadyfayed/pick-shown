// Pick Shown site behaviour — Alpine.js CSP components on interactive
// pages (vendored pinned build, no CDN/unsafe-eval; registered on
// alpine:init before alpine loads), vanilla fallback with the same
// behaviour on pages that ship no Alpine (plain pages + docs/site).
// State enhances only: content is server-rendered, no-JS still reads.
(function () {
"use strict";
document.documentElement.classList.add("js");
var STR = window.PS_STR || {};
function str(k, d) { return STR[k] || d; }
var AR = (document.documentElement.lang || "").indexOf("ar") === 0;
function digits(n) {
  var s = String(n);
  return AR ? s.replace(/[0-9]/g, function (c) { return "٠١٢٣٤٥٦٧٨٩"[+c]; }) : s;
}
function fmt(tpl, label) { return tpl.replace("{label}", label); }
/* E1 mobile nav takeover helpers (shared Alpine + vanilla paths) */
function navFocusable(panel) {
  return Array.prototype.filter.call(
    panel.querySelectorAll("a[href],button:not([disabled])"),
    function (el) { return el.offsetParent !== null; });
}
function navTrap(panel, e) {
  if (!panel || e.key !== "Tab") return;
  var f = navFocusable(panel);
  if (!f.length) return;
  var first = f[0], last = f[f.length - 1];
  if (e.shiftKey && document.activeElement === first) {
    e.preventDefault(); last.focus();
  } else if (!e.shiftKey && document.activeElement === last) {
    e.preventDefault(); first.focus();
  } else if (f.indexOf(document.activeElement) < 0) {
    e.preventDefault(); first.focus();
  }
}
function paletteOpen() {
  var p = document.querySelector(".palette.open");
  return !!p;
}
function revealAll() {
  var els = document.querySelectorAll(".reveal");
  if (!("IntersectionObserver" in window)) {
    els.forEach(function (el) { el.classList.add("in"); }); return;
  }
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    });
  }, { threshold: .12 });
  els.forEach(function (el, i) {
    el.style.setProperty("--d", (i % 3) * 70 + "ms"); io.observe(el);
  });
  setTimeout(function () { els.forEach(function (el) { el.classList.add("in"); }); }, 2500);
}
function copyText(t, done) {
  function fallback() {
    var ta = document.createElement("textarea");
    ta.value = t; document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (_) {}
    ta.remove(); done();
  }
  if (navigator.clipboard && navigator.clipboard.writeText)
    navigator.clipboard.writeText(t).then(done, fallback);
  else fallback();
}
function palHits(q) {
  q = (q || "").trim().toLowerCase();
  return (window.PS_PAGES || []).filter(function (p) {
    return !q || (p.t + " " + p.h).toLowerCase().indexOf(q) >= 0;
  });
}
function parts(text, q) {
  if (!q) return [text, "", ""];
  var i = text.toLowerCase().indexOf(q);
  if (i < 0) return [text, "", ""];
  return [text.slice(0, i), text.slice(i, i + q.length), text.slice(i + q.length)];
}
function searchHits(q, kind) {
  q = (q || "").trim().toLowerCase();
  return (window.PS_INDEX || []).filter(function (it) {
    return (kind === "all" || it.kind === kind) &&
      (!q || (it.name + " " + it.desc + " " + it.cat).toLowerCase().indexOf(q) >= 0);
  }).map(function (it) {
    var n = parts(it.name, q), d = parts(it.desc, q);
    return { name: it.name, desc: it.desc, cat: it.cat, kind: it.kind,
             nPre: n[0], nHit: n[1], nPost: n[2],
             dPre: d[0], dHit: d[1], dPost: d[2] };
  });
}
function syncUrl(params) {
  try {
    var u = new URL(location.href);
    Object.keys(params).forEach(function (k) {
      if (params[k]) u.searchParams.set(k, params[k]);
      else u.searchParams.delete(k);
    });
    history.replaceState(null, "", u);
  } catch (_) {}
}
function urlParam(k) {
  try { return new URL(location.href).searchParams.get(k) || ""; }
  catch (_) { return ""; }
}

/* ---------------- Alpine CSP components ---------------- */
document.addEventListener("alpine:init", function () {
  var A = window.Alpine;

  A.data("psPage", function () { return {
    init: function () { revealAll(); }
  }; });

  A.data("psPalette", function () { return {
    open: false, q: "", active: 0, lastFocus: null,
    get hits() {
      var self = this;
      return palHits(this.q).map(function (p, i) {
        return { t: p.t, h: p.h, domId: "pal-opt-" + i,
                 selected: String(i === self.active),
                 cls: i === self.active ? "active" : "" };
      });
    },
    get noHits() { return this.hits.length === 0; },
    get expanded() { return String(this.open); },
    get activeId() {
      var h = this.hits;
      return this.open && h.length ? h[Math.min(this.active, h.length - 1)].domId : "";
    },
    get palClass() { return this.open ? "palette open" : "palette"; },
    get strNoMatch() { return str("no_match", "No match — try “proof”"); },
    init: function () {
      var self = this;
      this.$watch("q", function () { self.active = 0; });
      document.querySelectorAll("[data-open-palette]").forEach(function (b) {
        b.addEventListener("click", function () { self.openPal(); });
      });
      document.addEventListener("keydown", function (e) {
        if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
          e.preventDefault(); self.open ? self.closePal() : self.openPal();
        } else if (e.key === "Escape" && self.open) self.closePal();
      });
    },
    openPal: function () {
      this.lastFocus = document.activeElement;
      this.open = true; this.q = ""; this.active = 0;
      var input = document.getElementById("pal-input");
      if (input) setTimeout(function () { input.focus(); }, 0);
    },
    closePal: function () {
      this.open = false;
      if (this.lastFocus && this.lastFocus.focus) this.lastFocus.focus();
    },
    backdrop: function (e) { if (e.target === this.$el) this.closePal(); },
    hover: function (e) {
      var h = e.currentTarget.dataset.h, hits = palHits(this.q);
      for (var i = 0; i < hits.length; i++)
        if (hits[i].h === h) { this.active = i; break; }
    },
    keys: function (e) {
      var n = palHits(this.q).length;
      if (e.key === "ArrowDown") { e.preventDefault(); this.active = n ? (this.active + 1) % n : 0; }
      else if (e.key === "ArrowUp") { e.preventDefault(); this.active = n ? (this.active - 1 + n) % n : 0; }
      else if (e.key === "Home") { e.preventDefault(); this.active = 0; }
      else if (e.key === "End") { e.preventDefault(); this.active = Math.max(0, n - 1); }
      else if (e.key === "Enter") {
        var hit = palHits(this.q)[this.active];
        if (hit) { e.preventDefault(); location.href = hit.h; }
      } else if (e.key === "Escape") { e.preventDefault(); this.closePal(); }
      var el = document.getElementById(this.activeId);
      if (el && el.scrollIntoView) el.scrollIntoView({ block: "nearest" });
    }
  }; });

  A.data("psNav", function () { return {
    open: false,
    get expanded() { return String(this.open); },
    get panelClass() { return this.open ? "takeover open" : "takeover"; },
    toggle: function () { this.open ? this.close() : this.openNav(); },
    openNav: function () {
      this.open = true;
      document.documentElement.classList.add("nav-open");
      var close = this.$root.querySelector("[data-nav-close]");
      if (close) setTimeout(function () { close.focus(); }, 0);
    },
    close: function () {
      if (!this.open) return;
      this.open = false;
      document.documentElement.classList.remove("nav-open");
      var toggle = this.$root.querySelector("[data-nav-toggle]");
      if (toggle && matchMedia("(max-width: 960px)").matches) toggle.focus();
    },
    keys: function (e) {
      if (e.key === "Escape" && !paletteOpen()) {
        e.preventDefault(); this.close();
      } else navTrap(this.$root.querySelector("[data-nav-panel]"), e);
    },
    init: function () {
      var self = this;
      var mq = matchMedia("(max-width: 960px)");
      var onChange = function () { if (!mq.matches) self.close(); };
      if (mq.addEventListener) mq.addEventListener("change", onChange);
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && self.open && !paletteOpen()) self.close();
      });
    }
  }; });

  A.data("psTop", function () { return {
    show: false,
    get topClass() { return this.show ? "back-top on" : "back-top"; },
    init: function () {
      var self = this;
      var on = function () { self.show = window.scrollY > 600; };
      window.addEventListener("scroll", on, { passive: true }); on();
    },
    top: function () {
      var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    }
  }; });

  A.data("psToc", function () { return {
    active: "",
    linkClass: function () {
      return this.$el.dataset.toc === this.active ? "toc-link on" : "toc-link";
    },
    linkCurrent: function () {
      return this.$el.dataset.toc === this.active ? "true" : "false";
    },
    init: function () {
      var self = this, links = this.$el.querySelectorAll("[data-toc]");
      if (!("IntersectionObserver" in window) || !links.length) return;
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) self.active = e.target.id; });
      }, { rootMargin: "-20% 0px -70% 0px" });
      links.forEach(function (a) {
        var t = document.getElementById(a.dataset.toc);
        if (t) io.observe(t);
      });
    }
  }; });

  A.data("psPicker", function () { return {
    picked: "", label: "", done: false, pop: false, logLines: [],
    get status() {
      if (this.done) return fmt(str("confirmed",
        "Confirmed: {label}. In the real kit this writes ui-picks.json and wakes the agent."), this.label);
      if (this.picked) return fmt(str("selected",
        "Selected: {label} — not committed until you confirm."), this.label);
      return str("nothing_selected", "Nothing selected yet. The agent waits.");
    },
    get statusClass() { return this.pop ? "pick-status pop" : "pick-status"; },
    get confirmDisabled() { return !this.picked; },
    get confirmLabel() {
      return this.done ? str("picked_again", "Picked ✓ — pick again to change")
                       : str("confirm_pick", "Confirm pick");
    },
    pressed: function () {
      return String(this.picked !== "" && this.picked === this.$el.dataset.pick);
    },
    setLog: function (tpl) {
      var stat = document.querySelectorAll("#gate-log [data-static]");
      stat.forEach(function (el) { el.remove(); });
      this.logLines = fmt(tpl, this.label).split("|").map(function (t, i) {
        return { text: t, cls: i === 0 ? "log-line a" : "log-line" };
      });
    },
    pick: function (e) {
      var b = e.currentTarget;
      this.picked = b.dataset.pick; this.done = false;
      this.label = this.picked === "none"
        ? str("none_of_these", "None of these")
        : "Option " + this.picked + " · " + (b.dataset.name || "");
      this.pop = false;
      var self = this;
      setTimeout(function () { self.pop = true; }, 0);
      this.setLog(str("gate_waiting",
        "gate: WAITING-HUMAN|pick received: {label}|commit: blocked until Confirm|recommendation: labelled only, never pre-picked"));
    },
    confirm: function () {
      if (!this.picked) return;
      this.done = true;
      this.setLog(str("gate_picked",
        "gate: HUMAN PICKED|pick: {label}|ui-picks.json written · agent wakes|next stage unlocked by your call, not the model's"));
    },
    init: function () {
      var self = this;
      document.addEventListener("keydown", function (e) {
        if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
        if (["1", "2", "3"].indexOf(e.key) >= 0) {
          var b = self.$el.querySelector('.opt[data-pick="' + e.key + '"]');
          if (b) self.pick({ currentTarget: b });
        }
      });
    }
  }; });

  A.data("psCopy", function () { return {
    label: str("copy", "Copy"), timer: null,
    copy: function () {
      var self = this;
      copyText(this.$el.dataset.copy || "", function () {
        self.label = str("copied", "Copied ✓");
        clearTimeout(self.timer);
        self.timer = setTimeout(function () { self.label = str("copy", "Copy"); }, 1800);
      });
    }
  }; });

  A.data("psCompare", function () { return {
    split: 50,
    get splitStyle() { return "--split:" + this.split + "%"; },
    init: function () {
      var r = this.$el.querySelector(".cmp-range");
      if (r) this.split = +r.value || 50;
    }
  }; });

  A.data("psFilters", function () { return {
    active: "all", counts: {},
    pressed: function () {
      return String(this.active === this.$el.dataset.filter);
    },
    countFor: function () {
      var b = this.$el.closest("[data-filter]");
      var f = b ? b.dataset.filter : "all";
      return "(" + digits(this.counts[f] || 0) + ")";
    },
    choose: function (e) { this.active = e.currentTarget.dataset.filter; },
    apply: function () {
      var f = this.active;
      document.querySelectorAll("[data-cat]").forEach(function (el) {
        el.hidden = !(f === "all" || el.dataset.cat === f);
      });
      document.querySelectorAll("[data-group-wrap]").forEach(function (w) {
        var any = Array.prototype.some.call(
          w.querySelectorAll("[data-cat]"), function (el) { return !el.hidden; });
        w.hidden = !any;
      });
      syncUrl({ f: f === "all" ? "" : f });
    },
    init: function () {
      var self = this, total = 0;
      document.querySelectorAll("[data-cat]").forEach(function (el) {
        self.counts[el.dataset.cat] = (self.counts[el.dataset.cat] || 0) + 1;
        total++;
      });
      this.counts.all = total;
      var f = urlParam("f");
      if (f && this.counts[f]) this.active = f;
      this.$watch("active", function () { self.apply(); });
      this.apply();
    }
  }; });

  A.data("psSearch", function () { return {
    q: "", kind: "all",
    get hits() { return searchHits(this.q, this.kind); },
    get noHits() { return this.hits.length === 0; },
    get countLabel() {
      var n = this.hits.length;
      var tpl = n === 1 ? str("result_one", "{n} result") : str("results", "{n} results");
      return tpl.replace("{n}", digits(n));
    },
    get strNoMatch() { return str("no_match", "No match — try “proof”"); },
    init: function () {
      var self = this;
      this.q = urlParam("q");
      var k = urlParam("kind");
      if (k === "skill" || k === "tool") this.kind = k;
      this.$watch("q", function () {
        syncUrl({ q: self.q, kind: self.kind === "all" ? "" : self.kind });
      });
      this.$watch("kind", function () {
        syncUrl({ q: self.q, kind: self.kind === "all" ? "" : self.kind });
      });
    }
  }; });
});

/* ---------------- Vanilla fallback (no Alpine) ---------------- */
function vanilla() {
  revealAll();
  /* E1 mobile nav takeover (same behaviour as psNav) */
  var navToggle = document.querySelector("[data-nav-toggle]"),
      navPanel = document.querySelector("[data-nav-panel]"),
      navClose = document.querySelector("[data-nav-close]"),
      navOpen = false;
  function setNav(open) {
    if (!navPanel || !navToggle) return;
    navOpen = open;
    navPanel.classList.toggle("open", open);
    navToggle.setAttribute("aria-expanded", String(open));
    document.documentElement.classList.toggle("nav-open", open);
    if (open && navClose) navClose.focus();
    else if (!open && matchMedia("(max-width: 960px)").matches)
      navToggle.focus();
  }
  if (navToggle && navPanel) {
    navToggle.addEventListener("click", function () { setNav(!navOpen); });
    if (navClose) navClose.addEventListener("click", function () {
      setNav(false);
    });
    navPanel.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && !paletteOpen()) {
        e.preventDefault(); setNav(false);
      } else navTrap(navPanel, e);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && navOpen && !paletteOpen()) setNav(false);
    });
    var navMq = matchMedia("(max-width: 960px)");
    var navMqChange = function () { if (!navMq.matches && navOpen) setNav(false); };
    if (navMq.addEventListener) navMq.addEventListener("change", navMqChange);
  }
  /* palette: keyboard + aria-activedescendant, text-bound rows */
  var pal = document.getElementById("palette"),
      input = document.getElementById("pal-input"),
      list = document.getElementById("pal-list"),
      active = 0, lastFocus = null;
  function renderPal() {
    if (!list) return;
    var hits = palHits(input ? input.value : "");
    active = Math.min(active, Math.max(0, hits.length - 1));
    list.textContent = "";
    if (!hits.length) {
      var li = document.createElement("li");
      li.className = "pal-none"; li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      li.textContent = str("no_match", "No match — try “proof”");
      list.appendChild(li);
    }
    hits.forEach(function (p, i) {
      var li = document.createElement("li");
      li.id = "pal-opt-" + i; li.setAttribute("role", "option");
      li.setAttribute("aria-selected", String(i === active));
      if (i === active) li.className = "active";
      var a = document.createElement("a");
      a.href = p.h; a.tabIndex = -1;
      var t = document.createElement("span"); t.textContent = p.t;
      var h = document.createElement("span");
      h.className = "hint"; h.textContent = p.h;
      a.appendChild(t); a.appendChild(h); li.appendChild(a);
      li.addEventListener("mouseenter", function () { active = i; renderPal(); });
      list.appendChild(li);
    });
    if (input) input.setAttribute("aria-activedescendant",
      hits.length ? "pal-opt-" + active : "");
  }
  function openPal() {
    if (!pal) return;
    lastFocus = document.activeElement;
    pal.classList.add("open"); pal.removeAttribute("hidden");
    active = 0; if (input) { input.value = ""; input.setAttribute("aria-expanded", "true"); }
    renderPal(); if (input) input.focus();
  }
  function closePal() {
    if (!pal) return;
    pal.classList.remove("open");
    if (input) input.setAttribute("aria-expanded", "false");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }
  document.querySelectorAll("[data-open-palette]").forEach(function (b) {
    b.addEventListener("click", openPal);
  });
  if (pal && input) {
    pal.addEventListener("click", function (e) { if (e.target === pal) closePal(); });
    input.addEventListener("input", function () { active = 0; renderPal(); });
    input.addEventListener("keydown", function (e) {
      var n = palHits(input.value).length;
      if (e.key === "ArrowDown") { e.preventDefault(); active = n ? (active + 1) % n : 0; renderPal(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); active = n ? (active - 1 + n) % n : 0; renderPal(); }
      else if (e.key === "Home") { e.preventDefault(); active = 0; renderPal(); }
      else if (e.key === "End") { e.preventDefault(); active = Math.max(0, n - 1); renderPal(); }
      else if (e.key === "Enter") {
        var hit = palHits(input.value)[active];
        if (hit) { e.preventDefault(); location.href = hit.h; }
      } else if (e.key === "Escape") { e.preventDefault(); closePal(); }
    });
  }
  document.addEventListener("keydown", function (e) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      pal && pal.classList.contains("open") ? closePal() : openPal();
    } else if (e.key === "Escape") closePal();
  });
  /* back to top */
  var top = document.querySelector(".back-top");
  if (top) {
    var onScroll = function () { top.classList.toggle("on", window.scrollY > 600); };
    window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
    top.addEventListener("click", function () {
      var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    });
  }
  /* copy */
  document.querySelectorAll("[data-copy]").forEach(function (b) {
    b.addEventListener("click", function () {
      copyText(b.dataset.copy, function () {
        b.textContent = str("copied", "Copied ✓");
        setTimeout(function () { b.textContent = str("copy", "Copy"); }, 1800);
      });
    });
  });
  /* compare */
  document.querySelectorAll(".compare").forEach(function (cmp) {
    var range = cmp.querySelector(".cmp-range");
    if (!range) return;
    var set = function () { cmp.style.setProperty("--split", range.value + "%"); };
    range.addEventListener("input", set); set();
  });
  /* filters */
  document.querySelectorAll("[data-filter-group]").forEach(function (group) {
    var btns = group.querySelectorAll(".fbtn");
    btns.forEach(function (b) {
      b.addEventListener("click", function () {
        btns.forEach(function (x) {
          x.setAttribute("aria-pressed", String(x === b));
        });
        var f = b.dataset.filter;
        document.querySelectorAll("[data-cat]").forEach(function (el) {
          el.hidden = !(f === "all" || el.dataset.cat === f);
        });
        document.querySelectorAll("[data-group-wrap]").forEach(function (w) {
          var any = Array.prototype.some.call(
            w.querySelectorAll("[data-cat]"), function (el) { return !el.hidden; });
          w.hidden = !any;
        });
        syncUrl({ f: f === "all" ? "" : f });
      });
    });
  });
  /* search */
  var sq = document.getElementById("search-q"),
      sf = document.getElementById("search-facet"),
      sres = document.getElementById("search-results"),
      scount = document.getElementById("search-count");
  if (sq && sres && window.PS_INDEX) {
    var run = function () {
      var hits = searchHits(sq.value, sf ? sf.value : "all");
      if (scount) scount.textContent =
        (hits.length === 1 ? str("result_one", "{n} result")
                           : str("results", "{n} results"))
          .replace("{n}", digits(hits.length));
      sres.textContent = "";
      hits.forEach(function (it) {
        var art = document.createElement("article");
        art.className = "row-item";
        var h3 = document.createElement("h3");
        h3.append(it.nPre, mark(it.nHit), it.nPost);
        var p = document.createElement("p");
        p.append(it.dPre, mark(it.dHit), it.dPost);
        var meta = document.createElement("div");
        meta.className = "meta"; meta.textContent = it.kind + " · " + it.cat;
        art.append(h3, p, meta); sres.appendChild(art);
      });
      if (!hits.length) {
        var art = document.createElement("article");
        art.className = "row-item";
        art.textContent = str("no_match", "No match — try “proof”");
        sres.appendChild(art);
      }
      syncUrl({ q: sq.value, kind: sf && sf.value !== "all" ? sf.value : "" });
    };
    var mark = function (t) {
      var m = document.createElement("mark"); m.textContent = t; return m;
    };
    sq.value = urlParam("q");
    if (sf && urlParam("kind")) sf.value = urlParam("kind");
    sq.addEventListener("input", run);
    if (sf) sf.addEventListener("change", run);
    run();
  }
}
if (document.readyState === "loading")
  document.addEventListener("DOMContentLoaded", function () {
    if (!window.Alpine) vanilla();
  });
else if (!window.Alpine) vanilla();
})();
