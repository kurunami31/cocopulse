/* CocoPulse Analytics — the season, in three dimensions
   The chart is plain CSS: twelve prisms sharing one perspective container.
   This file only adds the parts CSS cannot do — dragging the scene, stepping
   the readout with the keyboard, and growing the bars when they scroll in.
   All of it is optional: without JS the chart renders at full height. */
(function () {
  "use strict";

  var root = document.querySelector("[data-scene]");
  if (!root) return;

  var plane = root.querySelector("[data-plane]");
  // The readout lives in the copy column, beside the scene rather than in it.
  var readout = document.querySelector("[data-readout]");
  var bars = Array.prototype.slice.call(root.querySelectorAll("[data-bar]"));
  if (!plane || !bars.length) return;

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  var BASE_YAW = -22;
  var BASE_PITCH = -14;
  var YAW_MIN = -58;
  var YAW_MAX = 22;
  var PITCH_MIN = -38;
  var PITCH_MAX = -6;

  var yaw = BASE_YAW;
  var pitch = BASE_PITCH;

  var dragging = false;
  var moved = false;
  var startX = 0;
  var startY = 0;
  var startYaw = 0;
  var startPitch = 0;

  // The peak is the headline until someone touches the chart; after that the
  // readout follows the pointer, and a keyboard choice is left alone.
  var defaultText = readout ? readout.textContent : "";
  var locked = false;
  var selected = bars.indexOf(root.querySelector(".lp-3d-bar.is-peak"));

  function clamp(value, low, high) {
    return value < low ? low : value > high ? high : value;
  }

  function paint() {
    plane.style.transform =
      "rotateX(" + pitch.toFixed(2) + "deg) rotateY(" + yaw.toFixed(2) + "deg)";
  }

  function show(bar) {
    if (!bar) return;
    selected = bars.indexOf(bar);
    bars.forEach(function (item) {
      item.classList.toggle("is-on", item === bar);
    });
    if (readout) {
      readout.textContent = bar.getAttribute("data-month") + " \u00b7 " +
        bar.getAttribute("data-kg") + " kg";
    }
  }

  function restore() {
    if (locked) return;
    selected = bars.indexOf(root.querySelector(".lp-3d-bar.is-peak"));
    bars.forEach(function (item) {
      item.classList.remove("is-on");
    });
    if (readout) readout.textContent = defaultText;
  }

  function step(direction) {
    if (!bars.length) return;
    var next = selected < 0 ? 0 : selected + direction;
    if (next < 0) next = bars.length - 1;
    if (next >= bars.length) next = 0;
    locked = true;
    show(bars[next]);
  }

  function reset() {
    yaw = BASE_YAW;
    pitch = BASE_PITCH;
    locked = false;
    restore();
    paint();
  }

  /* ---- dragging ---- */

  function barAt(x, y) {
    var node = document.elementFromPoint(x, y);
    return node && node.closest ? node.closest("[data-bar]") : null;
  }

  root.addEventListener("pointerdown", function (event) {
    if (event.pointerType === "mouse" && event.button !== 0) return;
    dragging = true;
    moved = false;
    startX = event.clientX;
    startY = event.clientY;
    startYaw = yaw;
    startPitch = pitch;
    root.classList.add("is-dragging");
    if (root.setPointerCapture) {
      try {
        root.setPointerCapture(event.pointerId);
      } catch (error) {
        /* some browsers refuse capture on synthetic events; dragging still works */
      }
    }
  });

  root.addEventListener("pointermove", function (event) {
    if (!dragging) {
      var hovered = barAt(event.clientX, event.clientY);
      if (hovered) show(hovered);
      return;
    }

    var dx = event.clientX - startX;
    var dy = event.clientY - startY;
    if (!moved && Math.abs(dx) + Math.abs(dy) > 4) moved = true;
    if (!moved) return;

    // Right drag turns the row the way a hand would; down drag tips the top
    // towards the viewer so the columns are read from above.
    yaw = clamp(startYaw + dx * 0.28, YAW_MIN, YAW_MAX);
    pitch = clamp(startPitch - dy * 0.16, PITCH_MIN, PITCH_MAX);
    paint();
  });

  function endDrag(event) {
    if (!dragging) return;
    dragging = false;
    root.classList.remove("is-dragging");
    if (root.releasePointerCapture) {
      try {
        root.releasePointerCapture(event.pointerId);
      } catch (error) {
        /* already released */
      }
    }
    if (!moved) {
      var tapped = barAt(event.clientX, event.clientY);
      if (tapped) {
        locked = false;
        show(tapped);
      }
    }
  }

  root.addEventListener("pointerup", endDrag);
  root.addEventListener("pointercancel", function (event) {
    dragging = false;
    root.classList.remove("is-dragging");
    if (event.pointerId !== undefined && root.releasePointerCapture) {
      try {
        root.releasePointerCapture(event.pointerId);
      } catch (error) {
        /* already released */
      }
    }
  });

  root.addEventListener("pointerleave", function (event) {
    // A touch pointer disappears right after the tap; clearing there would
    // undo the selection the tap just made.
    if (!dragging && event.pointerType !== "touch") restore();
  });

  root.addEventListener("dblclick", reset);

  /* ---- keyboard ---- */

  root.addEventListener("keydown", function (event) {
    var key = event.key;

    if (key === "ArrowLeft" || key === "ArrowRight") {
      event.preventDefault();
      if (event.shiftKey) {
        yaw = clamp(yaw + (key === "ArrowRight" ? 6 : -6), YAW_MIN, YAW_MAX);
        paint();
      } else {
        step(key === "ArrowRight" ? 1 : -1);
      }
      return;
    }

    if (key === "ArrowUp" || key === "ArrowDown") {
      event.preventDefault();
      pitch = clamp(pitch + (key === "ArrowUp" ? 4 : -4), PITCH_MIN, PITCH_MAX);
      paint();
      return;
    }

    if (key === "Home" || key === "Escape") {
      event.preventDefault();
      reset();
    }
  });

  /* ---- grow in when the section is reached ---- */

  function grow() {
    window.setTimeout(function () {
      root.classList.add("is-in");
    }, 90);
  }

  if (reduce) {
    root.classList.add("is-in");
  } else {
    // `is-live` collapses the bars; `is-in` grows them back. Both are added
    // here so a visitor without JS still sees the finished chart.
    root.classList.add("is-live");
    if ("IntersectionObserver" in window) {
      var observer = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting) {
          observer.disconnect();
          grow();
        }
      }, { threshold: 0.2 });
      observer.observe(root);
    } else {
      grow();
    }
  }
})();
