/* Theme, mobile nav, loading bar — CocoPulse Analytics */
(function () {
  const root = document.documentElement;
  const KEY = "cocopulse-theme";

  // ---- theme ----
  function apply(mode) {
    root.classList.toggle("dark", mode === "dark");
    document.querySelectorAll("[data-theme-toggle]").forEach((b) => {
      b.setAttribute("aria-pressed", mode === "dark");
      b.title = mode === "dark" ? "Switch to light mode" : "Switch to dark mode";
    });
    window.dispatchEvent(new CustomEvent("cocopulse:theme", { detail: mode }));
  }
  const saved = localStorage.getItem(KEY);
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  apply(saved || (prefersDark ? "dark" : "light"));

  document.addEventListener("click", function (e) {
    const t = e.target.closest("[data-theme-toggle]");
    if (!t) return;
    e.preventDefault();
    const next = root.classList.contains("dark") ? "light" : "dark";
    localStorage.setItem(KEY, next);
    apply(next);
  });

  // ---- mobile nav ----
  const sidebar = document.querySelector("[data-sidebar]");
  const scrim = document.querySelector("[data-scrim]");
  function closeNav() { sidebar && sidebar.classList.remove("open"); scrim && scrim.remove(); }
  document.addEventListener("click", function (e) {
    if (e.target.closest("[data-nav-open]")) {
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
  window.addEventListener("keydown", (e) => { if (e.key === "Escape") closeNav(); });

  // ---- top loading bar on navigation ----
  const bar = document.querySelector("[data-loading]");
  if (bar) {
    window.addEventListener("pageshow", () => bar.classList.remove("run"));
    document.addEventListener("click", function (e) {
      const a = e.target.closest("a");
      if (!a || !a.href || a.target === "_blank" || a.href.startsWith("#")) return;
      if (a.origin !== location.origin) return;
      bar.classList.add("run");
    });
    window.addEventListener("submit", () => bar.classList.add("run"), true);
  }
})();
