/* Shared Chart.js theming for CocoPulse Analytics.
   Reads CSS custom properties so charts follow light/dark mode. */
(function () {
  function css(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }

  const FONT = "Outfit, ui-sans-serif, system-ui, sans-serif";

  // Chart.js cannot parse color-mix(); convert hex to rgba instead.
  function withAlpha(color, a) {
    if (typeof color !== "string") return color;
    let h = color.trim();
    if (h.startsWith("#")) {
      h = h.slice(1);
      if (h.length === 3) h = h.split("").map((c) => c + c).join("");
      const n = parseInt(h, 16);
      return "rgba(" + ((n >> 16) & 255) + ", " + ((n >> 8) & 255) + ", " + (n & 255) + ", " + a + ")";
    }
    if (h.startsWith("rgb(")) return h.replace("rgb(", "rgba(").replace(")", ", " + a + ")");
    return h;
  }

  function theme() {
    return {
      accent: css("--accent", "#1d6f52"),
      soft: css("--accent-soft", "#e6f1ec"),
      line: css("--line", "#e5e2db"),
      muted: css("--muted", "#6d685f"),
      subtle: css("--subtle", "#9d9789"),
      surface: css("--surface", "#ffffff"),
      ink: css("--ink", "#191815"),
    };
  }

  const registry = [];

  window.cpChart = function (canvasId, config) {
    const el = document.getElementById(canvasId);
    if (!el) return null;
    const t = theme();

    Chart.defaults.font.family = FONT;
    Chart.defaults.font.size = 11.5;
    Chart.defaults.color = t.subtle;

    config.options = config.options || {};
    config.options.responsive = true;
    config.options.maintainAspectRatio = false;
    config.options.interaction = { mode: "index", intersect: false };
    config.options.plugins = Object.assign(
      {
        legend: { display: false },
        tooltip: {
          backgroundColor: t.ink,
          titleColor: t.surface,
          bodyColor: t.surface,
          padding: 10,
          cornerRadius: 8,
          displayColors: false,
          titleFont: { weight: "600", size: 11.5 },
          bodyFont: { size: 12.5 },
        },
      },
      config.options.plugins || {}
    );

    const scales = config.options.scales || {};
    if (config.type === "bar" || config.type === "line") {
      scales.x = Object.assign(
        { grid: { display: false }, border: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 14 } },
        scales.x || {}
      );
      scales.y = Object.assign(
        {
          beginAtZero: true,
          grid: { color: t.line, drawTicks: false },
          border: { display: false },
          ticks: { padding: 8, maxTicksLimit: 6 },
        },
        scales.y || {}
      );
      config.options.scales = scales;
    }

    // dataset defaults
    (config.data.datasets || []).forEach((ds, i) => {
      if (config.type === "bar") {
        ds.backgroundColor = ds.backgroundColor || t.accent;
        ds.borderRadius = 5;
        ds.maxBarThickness = 34;
      }
      if (config.type === "line") {
        ds.borderColor = ds.borderColor || t.accent;
        ds.borderWidth = 2;
        ds.tension = 0.35;
        ds.pointRadius = 0;
        ds.pointHoverRadius = 4;
        ds.pointBackgroundColor = t.accent;
        ds.fill = ds.fill === undefined ? false : ds.fill;
        ds.backgroundColor = ds.fill ? withAlpha(t.accent, 0.14) : "transparent";
        if (ds.gradientFill) ds.backgroundColor = withAlpha(t.accent, 0.14);
      }
    });

    const chart = new Chart(el, config);
    registry.push(chart);
    return chart;
  };

  // re-theme on toggle
  window.addEventListener("cocopulse:theme", function () {
    registry.forEach((c) => {
      const t = theme();
      Chart.defaults.color = t.subtle;
      if (c.options.plugins?.tooltip) {
        c.options.plugins.tooltip.backgroundColor = t.ink;
        c.options.plugins.tooltip.titleColor = t.surface;
        c.options.plugins.tooltip.bodyColor = t.surface;
      }
      Object.values(c.options.scales || {}).forEach((s) => {
        if (s.grid) s.grid.color = t.line;
      });
      c.resize();
      c.update("none");
    });
  });
})();
