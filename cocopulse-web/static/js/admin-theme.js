/* CocoPulse admin — its own light/dark state, independent of the main app.
   The app stores under "cocopulse-theme"; the admin uses "cocopulse-admin-theme"
   so choosing a theme in one never changes the other. */
(function () {
  var KEY = "cocopulse-admin-theme";
  var root = document.documentElement;

  function apply(mode) {
    root.setAttribute("data-theme", mode);
    root.classList.toggle("dark", mode === "dark");
    document.querySelectorAll("[data-admin-theme]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(mode === "dark"));
      b.title = mode === "dark" ? "Admin: switch to light" : "Admin: switch to dark";
    });
  }

  function stored() {
    try {
      var v = localStorage.getItem(KEY);
      if (v === "dark" || v === "light") return v;
    } catch (e) {}
    return "light"; // admin has its own default; it does not follow the app or the OS
  }

  apply(stored());

  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-admin-theme]");
    if (!btn) return;
    e.preventDefault();
    var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try { localStorage.setItem(KEY, next); } catch (err) {}
    apply(next);
  });

  // Django ships its own toggle writing to a different key; ours is authoritative.
  document.addEventListener("DOMContentLoaded", function () { apply(stored()); });

  /* On phones the admin nav is an off-canvas panel (see admin.css). Add a
     backdrop that closes it, so it behaves like the app's drawer rather than
     leaving the panel stuck open. */
  function syncAdminNavScrim() {
    var main = document.querySelector("#main");
    if (!main) return;
    var open = main.classList.contains("shifted");
    var scrim = document.querySelector("[data-admin-scrim]");
    if (open && !scrim) {
      scrim = document.createElement("div");
      scrim.className = "admin-scrim";
      scrim.setAttribute("data-admin-scrim", "");
      scrim.addEventListener("click", function () {
        main.classList.remove("shifted");
        syncAdminNavScrim();
      });
      document.body.appendChild(scrim);
    } else if (!open && scrim) {
      scrim.remove();
    }
  }

  document.addEventListener("click", function (e) {
    if (e.target.closest("#toggle-nav-sidebar")) setTimeout(syncAdminNavScrim, 0);
  });
  document.addEventListener("DOMContentLoaded", syncAdminNavScrim);
  window.addEventListener("resize", syncAdminNavScrim);
})();
