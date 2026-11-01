/* CocoPulse Analytics — theme, sidebar, navigation */
(function () {
  const root = document.documentElement;
  const THEME_KEY = "cocopulse-theme";
  const SIDEBAR_KEY = "cocopulse-sidebar";

  /* ---------- theme ---------- */
  function applyTheme(mode) {
    root.classList.toggle("dark", mode === "dark");
    document.querySelectorAll("[data-theme-toggle]").forEach((b) => {
      b.setAttribute("aria-pressed", mode === "dark");
      b.title = mode === "dark" ? "Switch to light mode" : "Switch to dark mode";
    });
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", mode === "dark" ? "#100f0e" : "#f6f5f2");
    window.dispatchEvent(new CustomEvent("cocopulse:theme", { detail: mode }));
  }
  const savedTheme = localStorage.getItem(THEME_KEY);
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(savedTheme || (prefersDark ? "dark" : "light"));

  /* ---------- collapsible sidebar ---------- */
  function applySidebar(collapsed) {
    root.classList.toggle("sidebar-collapsed", collapsed);
    document.querySelectorAll("[data-collapse]").forEach((b) => {
      b.setAttribute("aria-expanded", String(!collapsed));
      b.title = collapsed ? "Expand sidebar" : "Collapse sidebar";
    });
  }
  applySidebar(localStorage.getItem(SIDEBAR_KEY) === "collapsed");

  /* ---------- global click handling ---------- */
  const sidebar = document.querySelector("[data-sidebar]");
  function closeNav() {
    if (sidebar) sidebar.classList.remove("open");
    const s = document.querySelector("[data-scrim]");
    if (s) s.remove();
  }

  document.addEventListener("click", function (e) {
    const themeBtn = e.target.closest("[data-theme-toggle]");
    if (themeBtn) {
      e.preventDefault();
      const next = root.classList.contains("dark") ? "light" : "dark";
      localStorage.setItem(THEME_KEY, next);
      applyTheme(next);
      return;
    }

    const collapseBtn = e.target.closest("[data-collapse]");
    if (collapseBtn) {
      e.preventDefault();
      const next = !root.classList.contains("sidebar-collapsed");
      localStorage.setItem(SIDEBAR_KEY, next ? "collapsed" : "expanded");
      applySidebar(next);
      return;
    }

    if (e.target.closest("[data-nav-open]")) {
      if (!sidebar) return;
      sidebar.classList.add("open");
      const s = document.createElement("div");
      s.className = "scrim";
      s.setAttribute("data-scrim", "");
      s.addEventListener("click", closeNav);
      document.body.appendChild(s);
      return;
    }

    if (e.target.closest("[data-nav-close]") || e.target.closest(".nav-link")) closeNav();
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeNav();
  });

  /* ---------- top loading bar (delayed so fast nav doesn't flash) ---------- */
  const bar = document.querySelector("[data-loading]");
  if (bar) {
    let timer = null;
    const start = () => { timer = setTimeout(() => bar.classList.add("run"), 200); };
    const stop = () => { clearTimeout(timer); bar.classList.remove("run"); };
    window.addEventListener("pageshow", stop);
    document.addEventListener("click", function (e) {
      const a = e.target.closest("a");
      if (!a || !a.href || a.target === "_blank" || a.href.startsWith("#")) return;
      if (a.origin !== location.origin) return;
      if (a.hasAttribute("download")) return;
      start();
    });
    window.addEventListener("submit", start, true);
  }
})();
