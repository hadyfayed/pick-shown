// Alpine lane starter components — CSP build only (@alpinejs/csp,
// pinned exact, vendored offline; standard build needs unsafe-eval).
// Load this file BEFORE the Alpine CSP script. No inline expressions
// in markup: every handler/state is a named method/property here.
// Strings arrive via data-* attributes rendered from the locale
// dictionaries (EN/AR single-source) — never hardcode copy here.
document.addEventListener("alpine:init", function () {
  Alpine.data("drawer", function () {
    return {
      open: false,
      toggle: function () { this.open = !this.open; },
      close: function () { this.open = false; }
    };
  });
  Alpine.data("accordion", function () {
    return {
      firstOpen: false,
      secondOpen: false,
      toggleFirst: function () { this.firstOpen = !this.firstOpen; },
      toggleSecond: function () { this.secondOpen = !this.secondOpen; }
    };
  });
  Alpine.data("tabs", function () {
    return {
      active: "one",
      get oneSelected() { return this.active === "one"; },
      get twoSelected() { return this.active === "two"; },
      get threeSelected() { return this.active === "three"; },
      select: function (event) {
        this.active = event.currentTarget.dataset.tab;
      }
    };
  });
  Alpine.data("modal", function () {
    return {
      open: false,
      opener: null,
      show: function (event) {
        this.opener = event.currentTarget;
        this.open = true;
        var self = this;
        this.$nextTick(function () { self.$refs.closeButton.focus(); });
      },
      close: function () {
        this.open = false;
        if (this.opener) { this.opener.focus(); }
      }
    };
  });
  Alpine.data("toast", function () {
    return {
      visible: false,
      message: "",
      timer: null,
      show: function () {
        this.message = this.$root.dataset.message || "";
        this.visible = true;
        clearTimeout(this.timer);
        var self = this;
        this.timer = setTimeout(function () { self.visible = false; }, 4000);
      }
    };
  });
  Alpine.data("emailForm", function () {
    return {
      email: "",
      message: "",
      invalid: false,
      get hasMessage() { return this.message !== ""; },
      get messageClass() { return this.invalid ? "error" : ""; },
      validate: function (event) {
        var ok = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(this.email.trim());
        this.invalid = !ok;
        this.message = ok ? this.$root.dataset.ok : this.$root.dataset.error;
        if (!ok) { event.preventDefault(); }
        // Valid: native submit proceeds (wire action/endpoint);
        // Alpine validates, it never gates the form.
      }
    };
  });
});
