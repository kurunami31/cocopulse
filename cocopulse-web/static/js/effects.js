/* CocoPulse Analytics — pointer physics
   Spotlight borders, magnetic buttons, tilt. Pure pointer events, no scroll listeners. */
(function () {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = window.matchMedia("(pointer: fine)").matches;
  if (!fine) return;

  /* ---------- spotlight border follows the cursor ---------- */
  function spotlight() {
    document.querySelectorAll("[data-spotlight]").forEach((el) => {
      if (el.dataset.spot === "on") return;
      el.dataset.spot = "on";
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", ((e.clientX - r.left) / r.width) * 100 + "%");
        el.style.setProperty("--my", ((e.clientY - r.top) / r.height) * 100 + "%");
      });
    });
  }

  /* ---------- magnetic buttons ---------- */
  function magnetic() {
    if (reduce) return;
    document.querySelectorAll("[data-magnetic]").forEach((el) => {
      if (el.dataset.mag === "on") return;
      el.dataset.mag = "on";
      const strength = 5;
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
    if (reduce) return;
    document.querySelectorAll("[data-tilt]").forEach((el) => {
      if (el.dataset.tilt === "on") return;
      el.dataset.tilt = "on";
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5;
        const y = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(900px) rotateY(${x * 4}deg) rotateX(${-y * 4}deg)`;
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });
  }

  function boot() { spotlight(); magnetic(); tilt(); }
  document.addEventListener("DOMContentLoaded", boot);
  window.addEventListener("pageshow", boot);
})();
