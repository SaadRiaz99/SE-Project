/* DRAIE interface behaviour: theme, navigation, filters and small UX helpers.
   No build step and no dependencies. Everything is progressive enhancement. */
(function () {
  "use strict";

  const root = document.documentElement;
  const body = document.body;
  const reduceMotion = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)").matches
    : false;

  /* ------------------------------------------------------------------ */
  /* Theme                                                               */
  /* ------------------------------------------------------------------ */
  const themeButtons = Array.from(document.querySelectorAll("[data-theme-toggle]"));

  function syncThemeButtons() {
    const isDark = root.dataset.theme === "dark";
    themeButtons.forEach(function (button) {
      button.setAttribute("aria-pressed", String(isDark));
      button.setAttribute(
        "aria-label",
        isDark ? "Switch to light mode" : "Switch to dark mode"
      );
      const sun = button.querySelector('[data-theme-icon="sun"]');
      const moon = button.querySelector('[data-theme-icon="moon"]');
      if (sun) sun.hidden = !isDark;
      if (moon) moon.hidden = isDark;
      const text = button.querySelector("[data-theme-label]");
      if (text) text.textContent = isDark ? "Light mode" : "Dark mode";
    });
  }

  themeButtons.forEach(function (button) {
    button.addEventListener("click", function () {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try {
        window.localStorage.setItem("draie-theme", next);
      } catch (error) {
        /* storage can be blocked; the theme still applies for this page */
      }
      syncThemeButtons();
    });
  });
  syncThemeButtons();

  /* ------------------------------------------------------------------ */
  /* Mobile sidebar                                                      */
  /* ------------------------------------------------------------------ */
  function setMenu(open) {
    body.classList.toggle("menu-open", open);
    const toggle = document.querySelector("[data-menu-toggle]");
    if (toggle) toggle.setAttribute("aria-expanded", String(open));
  }

  document.querySelectorAll("[data-menu-toggle]").forEach(function (button) {
    button.addEventListener("click", function () {
      setMenu(!body.classList.contains("menu-open"));
    });
  });
  document.querySelectorAll("[data-menu-close]").forEach(function (element) {
    element.addEventListener("click", function () {
      setMenu(false);
    });
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") setMenu(false);
  });

  /* ------------------------------------------------------------------ */
  /* Flash messages                                                      */
  /* ------------------------------------------------------------------ */
  function dismissFlash(element) {
    if (!element || element.classList.contains("is-leaving")) return;
    element.classList.add("is-leaving");
    window.setTimeout(function () {
      element.remove();
    }, 220);
  }

  document.querySelectorAll("[data-dismiss]").forEach(function (button) {
    button.addEventListener("click", function () {
      dismissFlash(button.closest(".flash"));
    });
  });
  document.querySelectorAll(".flash[data-autohide]").forEach(function (element) {
    window.setTimeout(function () {
      dismissFlash(element);
    }, 6000);
  });

  /* ------------------------------------------------------------------ */
  /* Password visibility                                                 */
  /* ------------------------------------------------------------------ */
  document.querySelectorAll("[data-toggle-password]").forEach(function (button) {
    button.addEventListener("click", function () {
      const wrap = button.closest(".input-wrap") || button.parentElement;
      const input = wrap ? wrap.querySelector("input") : null;
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      button.setAttribute("aria-pressed", String(show));
      button.setAttribute("aria-label", show ? "Hide password" : "Show password");
      const open = button.querySelector('[data-eye="open"]');
      const closed = button.querySelector('[data-eye="closed"]');
      if (open) open.hidden = show;
      if (closed) closed.hidden = !show;
    });
  });

  /* ------------------------------------------------------------------ */
  /* Table status filter chips                                           */
  /* ------------------------------------------------------------------ */
  document.querySelectorAll("[data-table-filter]").forEach(function (group) {
    const panel = group.closest(".panel");
    const table = panel ? panel.querySelector(".data-table") : null;
    if (!table) return;

    group.addEventListener("click", function (event) {
      const chip = event.target.closest("[data-filter]");
      if (!chip) return;
      group.querySelectorAll("[data-filter]").forEach(function (item) {
        item.classList.toggle("is-active", item === chip);
      });
      const value = chip.dataset.filter;
      table.querySelectorAll("tbody tr[data-status]").forEach(function (row) {
        row.hidden = value !== "all" && row.dataset.status !== value;
      });
    });
  });

  /* ------------------------------------------------------------------ */
  /* Demo account quick fill                                             */
  /* ------------------------------------------------------------------ */
  document.querySelectorAll("[data-fill-user]").forEach(function (button) {
    button.addEventListener("click", function () {
      const form = button.closest("form") || document.querySelector("form");
      if (!form) return;
      const username = form.querySelector('[name="username"]');
      const password = form.querySelector('[name="password"]');
      if (username) username.value = button.dataset.fillUser || "";
      if (password) password.value = button.dataset.fillPassword || "";
      if (username) username.focus();
    });
  });

  /* ------------------------------------------------------------------ */
  /* Password strength meter                                             */
  /* ------------------------------------------------------------------ */
  const strengthInput = document.querySelector("[data-strength-input]");
  if (strengthInput) {
    const bar = document.querySelector("[data-strength-bar]");
    const label = document.querySelector("[data-strength-label]");
    const levels = ["Too short", "Weak", "Fair", "Good", "Strong", "Excellent"];

    const update = function () {
      const value = strengthInput.value || "";
      let score = 0;
      if (value.length >= 8) score += 1;
      if (value.length >= 12) score += 1;
      if (/[a-z]/.test(value) && /[A-Z]/.test(value)) score += 1;
      if (/\d/.test(value)) score += 1;
      if (/[^A-Za-z0-9]/.test(value)) score += 1;

      const level = value.length === 0 ? 0 : Math.max(1, score);
      if (bar) {
        bar.style.width = (level / 5) * 100 + "%";
        bar.dataset.level = String(level);
      }
      if (label) label.textContent = value.length === 0 ? "Use 8+ characters" : levels[level];
      if (strengthInput.dataset.matchTarget) {
        const match = document.querySelector(strengthInput.dataset.matchTarget);
        if (match) {
          const ok = value.length > 0 && value === match.value;
          strengthInput.dataset.match = ok ? "yes" : "no";
        }
      }
    };

    strengthInput.addEventListener("input", update);
    update();
  }

  /* ------------------------------------------------------------------ */
  /* Animated counters                                                   */
  /* ------------------------------------------------------------------ */
  if (!reduceMotion) {
    document.querySelectorAll("[data-count]").forEach(function (element) {
      const target = Number(element.dataset.count);
      if (!Number.isFinite(target) || target <= 0) return;
      const duration = 650;
      const start = performance.now();
      element.textContent = "0";
      const tick = function (now) {
        const progress = Math.min(1, (now - start) / duration);
        const eased = 1 - Math.pow(1 - progress, 3);
        element.textContent = Math.round(target * eased).toLocaleString();
        if (progress < 1) window.requestAnimationFrame(tick);
      };
      window.requestAnimationFrame(tick);
    });
  }

  /* ------------------------------------------------------------------ */
  /* Network page: manual refresh button                                 */
  /* ------------------------------------------------------------------ */
  document.querySelectorAll("[data-live-refresh]").forEach(function (button) {
    button.addEventListener("click", function () {
      button.classList.add("is-spinning");
      window.setTimeout(function () {
        button.classList.remove("is-spinning");
      }, 700);
    });
  });
})();
