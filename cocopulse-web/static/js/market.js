/* Market board: refreshes the scoped quote table without reloading the page.
   The first paint is server-rendered, so the card is whole with JavaScript
   switched off — this file only keeps it current. */
(function () {
  "use strict";

  var root = document.querySelector("[data-market]");
  if (!root) return;

  var url = root.getAttribute("data-market-url");
  var body = root.querySelector("[data-market-body]");
  var tableWrap = root.querySelector("[data-market-table]");
  var empty = root.querySelector("[data-market-empty]");
  var tally = root.querySelector("[data-market-tally]");
  var stamp = root.querySelector("[data-market-stamp]");
  var status = root.querySelector("[data-market-status]");
  if (!url || !body || !tableWrap || !empty || !stamp) return;

  var INTERVAL = 60000;
  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var peso = new Intl.NumberFormat("en-PH", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });

  var lastStamps = new Map();
  var lastSignature = "";
  var timer = null;
  var stopped = false;
  var lastCheck = Date.now();

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function isoParts(iso) {
    var p = String(iso || "").split("-");
    return { y: Number(p[0]), m: Number(p[1]), d: Number(p[2]) };
  }

  function shortDate(iso) {
    var p = isoParts(iso);
    return p.d && p.m ? p.d + " " + MONTHS[p.m - 1] : String(iso || "");
  }

  function longDate(iso) {
    var p = isoParts(iso);
    return p.d && p.m && p.y ? shortDate(iso) + " " + p.y : String(iso || "");
  }

  function clock() {
    return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function readStamps() {
    var map = new Map();
    Array.prototype.forEach.call(body.querySelectorAll("tr"), function (tr) {
      map.set(tr.getAttribute("data-buyer") || "", tr.getAttribute("data-stamp") || "");
    });
    return map;
  }

  function signatureOf(map) {
    return Array.from(map.entries())
      .map(function (pair) { return pair[0] + "|" + pair[1]; })
      .sort()
      .join("&&");
  }

  function buildRow(q) {
    var tr = document.createElement("tr");
    var price = Number(q.price);
    var stampValue = price.toFixed(2) + "|" + q.date;
    tr.setAttribute("data-buyer", q.buyer);
    tr.setAttribute("data-stamp", stampValue);

    var buyerCell = el("td", "mk-who");
    buyerCell.appendChild(el("span", "mk-buyer", q.buyer));
    var source = el("span", "mk-soft mk-source", (q.grade || "") + " \u00b7 " + (q.cooperative || ""));
    source.title = (q.grade || "") + " \u00b7 " + (q.cooperative || "");
    buyerCell.appendChild(source);

    var priceCell = el("td", "num");
    priceCell.appendChild(el("b", "tnum", peso.format(price)));
    priceCell.appendChild(document.createTextNode(" "));
    priceCell.appendChild(el("span", "mk-unit", "PHP/kg"));

    var changeCell = el("td", "num");
    if (q.change === null || q.change === undefined) {
      changeCell.appendChild(el("span", "mk-flat", "First quote"));
    } else {
      var direction = q.change > 0 ? "is-up" : q.change < 0 ? "is-down" : "is-flat";
      var move = el(
        "span",
        "mk-move tnum " + direction,
        (q.change > 0 ? "+" : "") + peso.format(q.change)
      );
      if (q.previous !== null && q.previous !== undefined && q.previous_date) {
        move.title = "Previous quote " + peso.format(q.previous) +
          " PHP/kg on " + longDate(q.previous_date);
      }
      changeCell.appendChild(move);
    }

    var dateCell = el("td", "num mk-col-date");
    dateCell.appendChild(el("span", "mk-soft tnum", shortDate(q.date)));

    tr.appendChild(buyerCell);
    tr.appendChild(priceCell);
    tr.appendChild(changeCell);
    tr.appendChild(dateCell);
    return tr;
  }

  function paintTally(data) {
    if (!tally) return;
    tally.textContent = "";
    tally.appendChild(document.createTextNode("Average "));
    tally.appendChild(el("b", "tnum", "PHP " + peso.format(Number(data.average) || 0)));
    tally.appendChild(document.createTextNode(
      " per kg \u00b7 " + data.count + " buyer" + (data.count === 1 ? "" : "s")
    ));
    if (data.up || data.down || data.flat) {
      tally.appendChild(document.createTextNode(
        " \u00b7 " + data.up + " up, " + data.down + " down" +
        (data.flat ? ", " + data.flat + " unchanged" : "")
      ));
    }
    if (data.as_of) {
      tally.appendChild(document.createTextNode(" \u00b7 quoted through " + longDate(data.as_of)));
    }
  }

  /* Returns the number of quotes that changed since the previous paint. */
  function apply(data) {
    var quotes = data.quotes || [];
    var nextStamps = new Map();
    quotes.forEach(function (q) {
      nextStamps.set(q.buyer, Number(q.price).toFixed(2) + "|" + q.date);
    });

    var firstPaint = lastSignature === "";
    var changed = [];
    if (!firstPaint) {
      nextStamps.forEach(function (value, buyer) {
        if (lastStamps.get(buyer) !== value) changed.push(buyer);
      });
      lastStamps.forEach(function (_value, buyer) {
        if (!nextStamps.has(buyer)) changed.push(buyer);
      });
    }

    body.textContent = "";
    var changedSet = new Set(changed);
    quotes.forEach(function (q) {
      var row = buildRow(q);
      if (changedSet.has(q.buyer)) row.classList.add("is-updated");
      body.appendChild(row);
    });

    var hasQuotes = quotes.length > 0;
    tableWrap.hidden = !hasQuotes;
    empty.hidden = hasQuotes;
    if (hasQuotes) paintTally(data);

    lastStamps = nextStamps;
    lastSignature = signatureOf(nextStamps);
    return changed.length;
  }

  function offline(message) {
    root.classList.add("is-offline");
    stamp.classList.add("is-offline");
    stamp.textContent = message || "Offline \u00b7 retrying";
  }

  function poll() {
    if (stopped || root.getAttribute("data-busy") === "1") return;
    root.setAttribute("data-busy", "1");

    fetch(url, {
      credentials: "same-origin",
      cache: "no-store",
      headers: { Accept: "application/json" }
    })
      .then(function (res) {
        if (res.redirected) {
          stopped = true;
          if (timer) window.clearInterval(timer);
          offline("Signed out \u2014 reload to sign in");
          return null;
        }
        var type = res.headers.get("content-type") || "";
        if (!res.ok || type.indexOf("application/json") === -1) {
          throw new Error("HTTP " + res.status);
        }
        return res.json();
      })
      .then(function (data) {
        if (!data) return;
        var before = lastSignature;
        var changed = apply(data);
        root.classList.remove("is-offline");
        stamp.classList.remove("is-offline");
        stamp.textContent = (before && changed
          ? "Updated " + clock()
          : "Checked " + clock());

        if (!before) return;
        if (changed) {
          if (status) {
            status.textContent = "Market board updated: " + changed +
              (changed === 1 ? " quote changed." : " quotes changed.");
          }
        } else if (status && data.count === 0) {
          status.textContent = "No approved quotes are on the board.";
        }
      })
      .catch(function () {
        offline();
      })
      .then(function () {
        root.removeAttribute("data-busy");
        lastCheck = Date.now();
      });
  }

  // Seed the comparison from the server-rendered rows so the first poll does
  // not announce the quotes the reader can already see.
  lastStamps = readStamps();
  lastSignature = signatureOf(lastStamps);

  timer = window.setInterval(function () {
    if (!document.hidden) poll();
  }, INTERVAL);

  document.addEventListener("visibilitychange", function () {
    if (!document.hidden && Date.now() - lastCheck >= INTERVAL) poll();
  });
})();
