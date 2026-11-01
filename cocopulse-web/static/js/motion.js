/* CocoPulse Analytics — motion layer (GSAP + IntersectionObserver)
   Motion is motivated: reveal draws the eye to arriving content, count-up shows
   a value landing, page-enter confirms navigation.
   IntersectionObserver triggers the tweens (reliable, no scroll listeners);
   GSAP runs the easing. Everything collapses under prefers-reduced-motion. */
(function () {
  var gsap = window.gsap;
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Nothing is ever hidden unless GSAP is confirmed present — so content can
  // never get stuck invisible if a CDN fails.
  if (!gsap) return;
  document.documentElement.classList.add("gsap-ready");

  function revealAll() {
    gsap.set("[data-reveal]", { opacity: 1, y: 0, clearProps: "transform" });
  }

  if (reduce) {
    revealAll();
    return;
  }

  function boot() {
    var targets = Array.prototype.slice.call(document.querySelectorAll("[data-reveal]"));

    // GSAP owns the animation; IntersectionObserver decides when.
    function animateIn(el) {
      var order = parseInt(el.getAttribute("data-reveal") || "0", 10);
      gsap.fromTo(
        el,
        { opacity: 0, y: 14 },
        { opacity: 1, y: 0, duration: 0.55, ease: "power3.out", delay: Math.min(order, 8) * 0.05 }
      );
    }

    function countUp(el) {
      var raw = el.getAttribute("data-count");
      var target = parseFloat(raw);
      if (isNaN(target)) return;
      var dp = (raw.split(".")[1] || "").length;
      var proxy = { v: 0 };
      gsap.to(proxy, {
        v: target,
        duration: 1.05,
        ease: "power2.out",
        onUpdate: function () {
          el.textContent = proxy.v.toLocaleString(undefined, {
            minimumFractionDigits: dp,
            maximumFractionDigits: dp,
          });
        },
        onComplete: function () {
          el.textContent = target.toLocaleString(undefined, {
            minimumFractionDigits: dp,
            maximumFractionDigits: dp,
          });
        },
      });
    }

    var counted = new Set();

    if (!("IntersectionObserver" in window)) {
      targets.forEach(animateIn);
      document.querySelectorAll("[data-count]").forEach(countUp);
    } else {
      var io = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            var el = entry.target;
            animateIn(el);
            el.querySelectorAll("[data-count]").forEach(function (c) {
              if (!counted.has(c)) { counted.add(c); countUp(c); }
            });
            io.unobserve(el);
          });
        },
        { rootMargin: "0px 0px -6% 0px", threshold: 0.04 }
      );
      targets.forEach(function (el) { io.observe(el); });
    }

    /* page enter: confirm navigation happened */
    var wrap = document.querySelector(".wrap");
    if (wrap && wrap.children.length) {
      gsap.from(wrap.children, {
        opacity: 0,
        y: 8,
        duration: 0.38,
        ease: "power2.out",
        stagger: 0.04,
        clearProps: "opacity,transform",
      });
    }
  }

  // Safety net: whatever happens, nothing stays invisible.
  setTimeout(function () {
    document.querySelectorAll("[data-reveal]").forEach(function (el) {
      if (getComputedStyle(el).opacity === "0") gsap.set(el, { opacity: 1, y: 0 });
    });
  }, 1800);

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
  window.addEventListener("pageshow", boot);
})();
