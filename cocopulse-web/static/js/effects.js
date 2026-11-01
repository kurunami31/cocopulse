/* CocoPulse Analytics — interaction layer
   ReactBits-style effects, re-implemented in vanilla JS. */
(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = window.matchMedia("(pointer: fine)").matches;

  /* ---------- spotlight border ---------- */
  function spotlight() {
    if (!fine) return;
    document.querySelectorAll("[data-spotlight]").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", ((e.clientX - r.left) / r.width) * 100 + "%");
        el.style.setProperty("--my", ((e.clientY - r.top) / r.height) * 100 + "%");
      });
    });
  }

  /* ---------- magnetic buttons ---------- */
  function magnetic() {
    if (!fine || reduce) return;
    document.querySelectorAll("[data-magnetic]").forEach((el) => {
      const strength = 6;
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left - r.width / 2) / (r.width / 2);
        const y = (e.clientY - r.top - r.height / 2) / (r.height / 2);
        el.style.transform = `translate(${x * strength}px, ${y * strength}px)`;
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });
  }

  /* ---------- tilt cards ---------- */
  function tilt() {
    if (!fine || reduce) return;
    document.querySelectorAll("[data-tilt]").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(900px) rotateY(${x * 5}deg) rotateX(${-y * 5}deg) translateZ(0)`;
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });
  }

  /* ---------- count-up numbers ---------- */
  function countUp() {
    document.querySelectorAll("[data-count]").forEach((el) => {
      const raw = el.getAttribute("data-count");
      const target = parseFloat(raw);
      if (isNaN(target)) return;
      const decimals = (raw.split(".")[1] || "").length;
      const suffix = el.getAttribute("data-suffix") || "";
      const prefix = el.getAttribute("data-prefix") || "";
      if (reduce) { el.textContent = prefix + target.toFixed(decimals) + suffix; return; }
      const dur = 900;
      let start = null;
      function tick(t) {
        if (start === null) start = t;
        const p = Math.min((t - start) / dur, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = target * eased;
        el.textContent = prefix + val.toLocaleString(undefined, {
          minimumFractionDigits: decimals, maximumFractionDigits: decimals,
        }) + suffix;
        if (p < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
  }

  /* ---------- scroll reveal with stagger ---------- */
  function reveal() {
    const items = document.querySelectorAll("[data-reveal]");
    if (!items.length) return;
    if (reduce || !("IntersectionObserver" in window)) {
      items.forEach((el) => el.classList.add("in"));
      return;
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        const idx = el.getAttribute("data-reveal") || "0";
        el.style.setProperty("--d", parseInt(idx, 10) * 60 + "ms");
        el.classList.add("in");
        io.unobserve(el);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.05 });
    items.forEach((el) => io.observe(el));
  }

  function boot() { spotlight(); magnetic(); tilt(); countUp(); reveal(); }
  document.addEventListener("DOMContentLoaded", boot);
  // re-run after view transitions swap the DOM
  window.addEventListener("pageshow", boot);
})();
