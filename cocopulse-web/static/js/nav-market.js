/* Close the public nav's market panel on an outside click or Escape. The
   disclosure itself is a native <details>, so this only adds the niceties. */
(function () {
  "use strict";

  var wraps = document.querySelectorAll("details[data-market-pop]");
  if (!wraps.length) return;

  function close(wrap) {
    if (wrap.open) wrap.open = false;
  }

  wraps.forEach(function (wrap) {
    var summary = wrap.querySelector("summary");

    document.addEventListener("click", function (event) {
      if (wrap.open && !wrap.contains(event.target)) close(wrap);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && wrap.open) {
        close(wrap);
        if (summary) summary.focus();
      }
    });

    // Do not restore an open panel when the visitor comes back via bfcache.
    wrap.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        close(wrap);
      });
    });
  });
})();
