/* CocoPulse Analytics — theme, sidebar tree, search, rail flyout, mobile bar */
(function () {
  var root = document.documentElement;
  var THEME_KEY = "cocopulse-theme";
  var SIDEBAR_KEY = "cocopulse-sidebar";
  var GROUPS_KEY = "cocopulse-groups";

  /* ---------------- theme ---------------- */
  function applyTheme(mode) {
    root.classList.toggle("dark", mode === "dark");
    document.querySelectorAll("[data-theme-toggle]").forEach(function (b) {
      b.setAttribute("aria-pressed", String(mode === "dark"));
      b.title = mode === "dark" ? "Switch to light theme" : "Switch to dark theme";
    });
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", mode === "dark" ? "#100f0e" : "#f6f5f2");
    window.dispatchEvent(new CustomEvent("cocopulse:theme", { detail: mode }));
  }
  var savedTheme = null;
  try { savedTheme = localStorage.getItem(THEME_KEY); } catch (e) {}
  applyTheme(savedTheme || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

  /* ---------------- sidebar rail ---------------- */
  function applySidebar(collapsed) {
    root.classList.toggle("sidebar-collapsed", collapsed);
    document.querySelectorAll("[data-collapse]").forEach(function (b) {
      b.setAttribute("aria-expanded", String(!collapsed));
      b.title = collapsed ? "Expand sidebar" : "Collapse sidebar";
    });
    hideFlyout();
  }
  var savedSidebar = null;
  try { savedSidebar = localStorage.getItem(SIDEBAR_KEY); } catch (e) {}
  applySidebar(savedSidebar === "collapsed");

  var isRail = function () {
    return root.classList.contains("sidebar-collapsed") && window.matchMedia("(min-width: 1024px)").matches;
  };

  /* ---------------- nav groups ---------------- */
  var groups = {};
  try { groups = JSON.parse(localStorage.getItem(GROUPS_KEY) || "{}"); } catch (e) { groups = {}; }

  function saveGroups() {
    try { localStorage.setItem(GROUPS_KEY, JSON.stringify(groups)); } catch (e) {}
  }

  function setGroup(group, open) {
    if (!group) return;
    var key = group.getAttribute("data-key");
    group.classList.toggle("open", open);
    var btn = group.querySelector("[data-group-btn]");
    if (btn) {
      btn.classList.toggle("is-open", open);
      // The chevron turns for sighted users; this carries the same state to
      // assistive tech. Set it here so the first paint and every toggle agree.
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    }
    if (key) { groups[key] = open; }
  }

  /* The rail flyout marks one button at a time and strips the mark from every
     other, which would leave the expanded sidebar showing a closed chevron for
     sections that are actually open. Re-read each group's own state instead. */
  function syncGroupButtons() {
    document.querySelectorAll(".nav-group").forEach(function (group) {
      var btn = group.querySelector("[data-group-btn]");
      if (!btn) return;
      var open = group.classList.contains("open");
      btn.classList.toggle("is-open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  var hasSaved = Object.keys(groups).length > 0;
  var groupEls = document.querySelectorAll(".nav-group");
  groupEls.forEach(function (g) {
    var key = g.getAttribute("data-key");
    var hasActive = !!g.querySelector(".nav-link.is-active");
    // first visit: open everything; afterwards respect what the user chose
    var open = hasActive || (hasSaved ? groups[key] === true : true);
    setGroup(g, open);
  });
  saveGroups();

  /* ---------------- flyout (rail) ---------------- */
  var flyout = document.createElement("div");
  flyout.className = "nav-flyout";
  flyout.setAttribute("role", "menu");
  document.body.appendChild(flyout);

  var flyoutTimer = null;
  var flyoutOwner = null;
  var flyoutPinned = false; // clicked open: survives the pointer leaving

  function markFlyoutOwner(el, on) {
    document.querySelectorAll("[data-group-btn].is-open").forEach(function (b) {
      b.classList.remove("is-open");
      b.setAttribute("aria-expanded", "false");
    });
    if (on && el) {
      el.classList.add("is-open");
      el.setAttribute("aria-expanded", "true");
    }
  }

  function hideFlyout() {
    clearTimeout(flyoutTimer);
    flyoutPinned = false;
    flyoutOwner = null;
    if (flyout) flyout.classList.remove("show");
    markFlyoutOwner(null, false);
    // Only the rail borrows the `is-open`/`aria-expanded` marks for its flyout;
    // outside it they belong to the groups themselves.
    if (!root.classList.contains("sidebar-collapsed")) syncGroupButtons();
  }

  function showFlyout(el) {
    if (!isRail()) return;
    var r = el.getBoundingClientRect();
    var group = el.closest(".nav-group");
    var html = "";

    if (group) {
      html += '<div class="fl-title">' + (el.getAttribute("data-label") || "") + "</div>";
      group.querySelectorAll(".nav-link").forEach(function (a) {
        html += '<a role="menuitem" href="' + a.getAttribute("href") + '"' +
          (a.classList.contains("is-active") ? ' class="is-active"' : "") + ">" +
          (a.getAttribute("data-label") || a.textContent.trim()) + "</a>";
      });
    } else {
      html += '<div class="fl-title">' + (el.getAttribute("data-label") || "") + "</div>";
    }

    flyout.innerHTML = html;
    flyout.style.left = r.right + 10 + "px";
    flyout.style.top = Math.max(8, Math.min(r.top - 4, window.innerHeight - 260)) + "px";
    flyout.classList.add("show");
    flyoutOwner = el;
    markFlyoutOwner(el, true);
  }

  /* ---------------- search ---------------- */
  var search = document.getElementById("navSearch");
  var nav = document.getElementById("navRoot");

  function filterNav(q) {
    if (!nav) return;
    q = (q || "").trim().toLowerCase();
    nav.querySelectorAll(".nav-group").forEach(function (g) {
      var any = false;
      g.querySelectorAll(".nav-link").forEach(function (a) {
        var label = (a.getAttribute("data-label") || "").toLowerCase();
        var hit = !q || label.indexOf(q) !== -1;
        a.classList.toggle("is-hidden", !hit);
        if (hit) any = true;
      });
      g.classList.toggle("is-hidden", !!q && !any);
      if (q && any) setGroup(g, true);
    });
    nav.querySelectorAll(":scope > .nav-link").forEach(function (a) {
      var label = (a.getAttribute("data-label") || "").toLowerCase();
      a.classList.toggle("is-hidden", !!q && label.indexOf(q) === -1);
    });
    saveGroups();
  }

  if (search) {
    search.addEventListener("input", function () { filterNav(search.value); });
    search.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { search.value = ""; filterNav(""); search.blur(); }
    });
  }

  /* ---------------- mobile drawer ---------------- */
  var sidebar = document.querySelector("[data-sidebar]");
  var drawerReturnFocus = null;

  function drawerFocusables() {
    if (!sidebar) return [];
    return Array.prototype.filter.call(
      sidebar.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      ),
      function (el) { return el.offsetParent !== null; }
    );
  }

  // The drawer covers the page, so the page must stop taking focus while it is
  // open: otherwise Tab walks into links hidden behind the scrim and a screen
  // reader reads the dashboard underneath the menu.
  function setPageInert(on) {
    var shell = sidebar && sidebar.parentElement;
    if (!shell) return;
    Array.prototype.forEach.call(shell.children, function (el) {
      if (el !== sidebar) el.inert = on;
    });
    var bar = document.querySelector(".mobilebar");
    if (bar) bar.inert = on;
  }

  function setTriggers(open) {
    document.querySelectorAll("[data-nav-open]").forEach(function (b) {
      b.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  function openDrawer() {
    if (!sidebar) return;
    var wasOpen = sidebar.classList.contains("open");
    sidebar.classList.add("open");
    // freeze the page behind the drawer so a swipe scrolls the menu, not the page
    document.body.style.overflow = "hidden";
    if (!document.querySelector("[data-scrim]")) {
      var s = document.createElement("div");
      s.className = "scrim";
      s.setAttribute("data-scrim", "");
      s.addEventListener("click", closeDrawer);
      document.body.appendChild(s);
    }
    setPageInert(true);
    setTriggers(true);
    if (!wasOpen) {
      drawerReturnFocus = document.activeElement;
      var first = drawerFocusables()[0];
      // Move focus into the menu so the next Tab stays inside it. Not on a
      // re-open (the bottom bar asks for a section), where focus is already in.
      if (first) first.focus({ preventScroll: true });
    }
  }
  function closeDrawer() {
    var wasOpen = sidebar && sidebar.classList.contains("open");
    if (sidebar) sidebar.classList.remove("open");
    document.body.style.overflow = "";
    var s = document.querySelector("[data-scrim]");
    if (s) s.remove();
    if (wasOpen) {
      setPageInert(false);
      setTriggers(false);
      if (drawerReturnFocus && document.contains(drawerReturnFocus)) {
        drawerReturnFocus.focus({ preventScroll: true });
      }
    }
    drawerReturnFocus = null;
  }

  /* ---------------- global click ---------------- */
  document.addEventListener("click", function (e) {
    var t;

    // clicking anywhere else dismisses a pinned rail dropdown
    if (flyoutPinned && !e.target.closest(".nav-flyout") && !e.target.closest("[data-group-btn]")) {
      hideFlyout();
    }

    if ((t = e.target.closest("[data-theme-toggle]"))) {
      e.preventDefault();
      var next = root.classList.contains("dark") ? "light" : "dark";
      try { localStorage.setItem(THEME_KEY, next); } catch (err) {}
      applyTheme(next);
      return;
    }

    if ((t = e.target.closest("[data-collapse]"))) {
      e.preventDefault();
      var collapsed = !root.classList.contains("sidebar-collapsed");
      try { localStorage.setItem(SIDEBAR_KEY, collapsed ? "collapsed" : "expanded"); } catch (err) {}
      applySidebar(collapsed);
      return;
    }

    if ((t = e.target.closest("[data-group-btn]"))) {
      e.preventDefault();
      // In the rail the sidebar stays collapsed and the group opens as a dropdown.
      if (isRail()) {
        if (flyoutPinned && flyoutOwner === t) {
          hideFlyout();
        } else {
          flyoutPinned = true;
          showFlyout(t);
        }
        return;
      }
      var group = t.closest(".nav-group");
      setGroup(group, !group.classList.contains("open"));
      saveGroups();
      return;
    }

    if ((t = e.target.closest("[data-open-section]"))) {
      e.preventDefault();
      var key = t.getAttribute("data-open-section");
      openDrawer();
      var g = nav && nav.querySelector('.nav-group[data-key="' + key + '"]');
      if (g) { setGroup(g, true); saveGroups(); }
      return;
    }

    if (e.target.closest("[data-nav-open]")) {
      e.preventDefault();
      openDrawer();
      return;
    }

    if (e.target.closest("[data-nav-close]") || e.target.closest(".nav-link")) closeDrawer();
  });

  window.addEventListener("keydown", function (e) {
    if (e.key === "Escape") { closeDrawer(); hideFlyout(); return; }
    // Keep Tab inside the open drawer; with the page inert, letting focus fall
    // out would put it on the body and lose the user's place.
    if (
      e.key === "Tab" && sidebar && sidebar.classList.contains("open") &&
      window.matchMedia("(max-width: 1023px)").matches
    ) {
      var items = drawerFocusables();
      if (items.length) {
        var first = items[0];
        var last = items[items.length - 1];
        var inside = sidebar.contains(document.activeElement);
        if (e.shiftKey && (!inside || document.activeElement === first)) {
          e.preventDefault();
          last.focus();
        } else if (!e.shiftKey && (!inside || document.activeElement === last)) {
          e.preventDefault();
          first.focus();
        }
      }
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (window.matchMedia("(min-width: 1024px)").matches) {
        if (search) search.focus();
      } else {
        openDrawer();
        if (search) setTimeout(function () { search.focus(); }, 180);
      }
    }
  });

  /* ---------------- rail flyout wiring ---------------- */
  document.querySelectorAll(".nav-group-btn, .nav-link").forEach(function (el) {
    el.addEventListener("pointerenter", function () {
      if (!isRail() || flyoutPinned) return;
      clearTimeout(flyoutTimer);
      flyoutTimer = setTimeout(function () { showFlyout(el); }, 90);
    });
    el.addEventListener("pointerleave", function () {
      if (flyoutPinned) return; // a clicked-open dropdown waits to be dismissed
      hideFlyout();
    });
  });
  document.querySelector(".nav") && document.querySelector(".nav").addEventListener("scroll", hideFlyout);

  /* ---------------- loading bar (delayed so fast nav never flashes) ---------------- */
  var bar = document.querySelector("[data-loading]");
  if (bar) {
    var t2 = null;
    var start = function () { t2 = setTimeout(function () { bar.classList.add("run"); }, 200); };
    var stop = function () { clearTimeout(t2); bar.classList.remove("run"); };
    window.addEventListener("pageshow", stop);
    document.addEventListener("click", function (e) {
      var a = e.target.closest("a");
      if (!a || !a.href || a.target === "_blank" || a.hasAttribute("download")) return;
      if (a.href.charAt(0) === "#" || a.origin !== location.origin) return;
      start();
    });
    window.addEventListener("submit", start, true);
  }
})();
