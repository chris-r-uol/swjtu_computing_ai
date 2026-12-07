/* Logistic regression: the same weighted sum, squashed into a probability,
   and the threshold that nobody reports.

   The model is fixed. The only control that matters is the threshold, and
   the whole point of the page is that moving it changes who you miss
   without necessarily changing your accuracy at all.

   SWJTU x ITS Leeds — Computing with AI
*/

(function logistic() {
  "use strict";

  const W = window.ModelWidget;
  const root = document.getElementById("lg");
  if (!root || !W) return;

  const { fmt, pct, escape, eqRow, eqTable } = W;

  /* ------------------------------------------------------------- the data */

  /* Collision records shaped like STATS19: a speed limit in mph, how many
     vehicles were involved, and whether anyone was seriously hurt. The
     model on this page uses the speed limit only — the vehicle count is
     here because the decision-tree page uses the same records and does
     look at it. */
  const CRASHES = [
    { mph: 20, veh: 2, serious: 0 }, { mph: 20, veh: 1, serious: 0 },
    { mph: 20, veh: 3, serious: 0 }, { mph: 20, veh: 2, serious: 0 },
    { mph: 30, veh: 2, serious: 0 }, { mph: 30, veh: 3, serious: 0 },
    { mph: 30, veh: 1, serious: 1 }, { mph: 30, veh: 2, serious: 0 },
    { mph: 30, veh: 4, serious: 0 }, { mph: 30, veh: 2, serious: 0 },
    { mph: 40, veh: 2, serious: 0 }, { mph: 40, veh: 1, serious: 1 },
    { mph: 40, veh: 3, serious: 0 }, { mph: 40, veh: 2, serious: 0 },
    { mph: 50, veh: 2, serious: 1 }, { mph: 50, veh: 1, serious: 1 },
    { mph: 50, veh: 3, serious: 0 }, { mph: 50, veh: 2, serious: 0 },
    { mph: 60, veh: 1, serious: 1 }, { mph: 60, veh: 2, serious: 1 },
    { mph: 60, veh: 2, serious: 0 }, { mph: 60, veh: 3, serious: 1 },
    { mph: 70, veh: 2, serious: 1 }, { mph: 70, veh: 1, serious: 1 },
  ];

  /* Fitted by gradient ascent on these 24 records, in the working kept with
     this page. Fixed here because the page is about the threshold, not
     about training. */
  const Wt = 0.1047;
  const B = -5.0906;

  const zOf = (mph) => Wt * mph + B;
  const pOf = (mph) => 1 / (1 + Math.exp(-zOf(mph)));

  /* The speed at which the curve crosses a given threshold — the cut-off
     the threshold actually implies. */
  const cutoffFor = (t) => (Math.log(t / (1 - t)) - B) / Wt;

  const BASELINE = CRASHES.filter((c) => !c.serious).length / CRASHES.length;

  function tally(t) {
    let tp = 0, fp = 0, fn = 0, tn = 0;
    for (const c of CRASHES) {
      const called = pOf(c.mph) >= t ? 1 : 0;
      if (called && c.serious) tp += 1;
      else if (called && !c.serious) fp += 1;
      else if (!called && c.serious) fn += 1;
      else tn += 1;
    }
    const n = CRASHES.length;
    return {
      tp, fp, fn, tn,
      accuracy: (tp + tn) / n,
      recall: tp + fn ? tp / (tp + fn) : 0,
      precision: tp + fp ? tp / (tp + fp) : 0,
    };
  }

  /* --------------------------------------------------------------- figure */

  const plot = W.createPlot({
    w: 560, h: 448, left: 62, right: 544, top: 22, bottom: 372,
    xDomain: [14, 76], yDomain: [-0.1, 1.18],
  });
  const XT = [20, 30, 40, 50, 60, 70];
  const YT = [0, 0.2, 0.4, 0.6, 0.8, 1];

  /* Records at the same speed limit would land on top of each other, so
     spread each group evenly across a few mph of the axis. */
  function jittered() {
    const groups = {};
    CRASHES.forEach((c, i) => {
      const key = `${c.mph}-${c.serious}`;
      (groups[key] = groups[key] || []).push(i);
    });
    const at = new Array(CRASHES.length);
    Object.values(groups).forEach((idx) => {
      const span = 5.2;
      idx.forEach((i, k) => {
        const offset = idx.length === 1 ? 0
          : -span / 2 + (span * k) / (idx.length - 1);
        at[i] = CRASHES[i].mph + offset;
      });
    });
    return at;
  }
  const XJ = jittered();

  function drawFigure(svg, frame, t, showCurve) {
    const cut = cutoffFor(t);
    const bits = [];
    bits.push(`<title id="lg-chart-title">Probability of a serious collision
      against speed limit, with the 24 records and the current
      threshold.</title>`);
    bits.push(plot.defs());

    const inner = [];

    /* Shading by the decision, not by the probability: everything to the
       right of the cut-off is called serious. */
    const x0 = Math.max(plot.x0, Math.min(plot.x1, cut));
    inner.push(`<rect x="${plot.sx(plot.x0)}" y="${plot.T}"
      width="${Math.max(0, plot.sx(x0) - plot.sx(plot.x0))}"
      height="${plot.B - plot.T}" fill="var(--brand)" opacity="0.08"></rect>`);
    inner.push(`<rect x="${plot.sx(x0)}" y="${plot.T}"
      width="${Math.max(0, plot.sx(plot.x1) - plot.sx(x0))}"
      height="${plot.B - plot.T}" fill="var(--accent)" opacity="0.1"></rect>`);

    inner.push(plot.grid(XT, YT));

    // The threshold, and the speed it works out to.
    inner.push(`<line x1="${plot.L}" y1="${plot.sy(t)}" x2="${plot.R}"
      y2="${plot.sy(t)}" stroke="var(--warn)" stroke-width="2"
      stroke-dasharray="6 4"></line>`);
    inner.push(`<text x="${plot.L + 8}" y="${plot.sy(t) - 7}" font-size="11.5"
      font-weight="600" fill="var(--warn)" stroke="var(--page)"
      stroke-width="3" paint-order="stroke">threshold ${fmt(t)}</text>`);

    if (cut > plot.x0 && cut < plot.x1) {
      inner.push(`<line x1="${plot.sx(cut)}" y1="${plot.T}"
        x2="${plot.sx(cut)}" y2="${plot.B}" stroke="var(--warn)"
        stroke-width="2" stroke-dasharray="6 4"></line>`);
      inner.push(`<text x="${plot.sx(cut) + 7}" y="${plot.B - 10}"
        font-size="11.5" font-weight="600" fill="var(--warn)"
        stroke="var(--page)" stroke-width="3" paint-order="stroke"
        >= ${cut.toFixed(1)} mph</text>`);
    }

    if (showCurve) {
      const pts = [];
      for (let i = 0; i <= 160; i += 1) {
        const x = plot.x0 + ((plot.x1 - plot.x0) * i) / 160;
        pts.push(`${plot.sx(x)},${plot.sy(pOf(x))}`);
      }
      inner.push(`<polyline points="${pts.join(" ")}" fill="none"
        stroke="var(--page)" stroke-width="6" opacity="0.85"></polyline>`);
      inner.push(`<polyline points="${pts.join(" ")}" fill="none"
        stroke="var(--ink)" stroke-width="2.6"></polyline>`);
    }

    inner.push(`<text x="${plot.L + 10}" y="${plot.T + 16}" font-size="12"
      font-weight="600" fill="var(--brand)" opacity="0.9"
      stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
      >called slight</text>`);
    inner.push(`<text x="${plot.R - 10}" y="${plot.T + 16}" font-size="12"
      font-weight="600" text-anchor="end" fill="var(--accent)" opacity="0.9"
      stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
      >called serious</text>`);

    bits.push(plot.clipped(inner.join("")));

    bits.push(plot.axes({
      xTicks: XT, yTicks: YT,
      yFormat: (v) => v.toFixed(1),
      xLabel: "speed limit of the road (mph)",
      yLabel: "p &mdash; probability this was serious",
      yTitleX: 16,
    }));

    // The records, drawn at their true outcome rather than their probability.
    CRASHES.forEach((c, i) => {
      const cx = plot.sx(XJ[i]);
      const cy = plot.sy(c.serious ? 0.97 : 0.03);
      const called = pOf(c.mph) >= t ? 1 : 0;
      if (called !== c.serious) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="9.5" fill="none"
          stroke="var(--warn)" stroke-width="2.3"></circle>`);
      }
      const size = i === frame.row ? 6.6 : 5;
      bits.push(c.serious
        ? `<circle cx="${cx}" cy="${cy}" r="${size}" fill="var(--accent)"
           stroke="var(--page)" stroke-width="1.4"></circle>`
        : `<rect x="${cx - size}" y="${cy - size}" width="${size * 2}"
           height="${size * 2}" rx="1.5" fill="var(--brand)"
           stroke="var(--page)" stroke-width="1.4"></rect>`);
    });

    // The selected record, joined up to its place on the curve.
    const c = CRASHES[frame.row];
    const cx = plot.sx(XJ[frame.row]);
    const cy = plot.sy(c.serious ? 0.97 : 0.03);
    const py = plot.sy(pOf(c.mph));
    bits.push(`<line x1="${plot.sx(c.mph)}" y1="${py}" x2="${cx}" y2="${cy}"
      stroke="var(--ink-faint)" stroke-width="1.4"
      stroke-dasharray="3 3"></line>`);
    bits.push(`<circle cx="${plot.sx(c.mph)}" cy="${py}" r="5.5"
      fill="var(--page)" stroke="var(--ink)" stroke-width="2.4"></circle>`);
    bits.push(`<circle class="mw-halo" cx="${cx}" cy="${cy}" r="12"
      fill="none" stroke="var(--ink)" stroke-width="1.8"></circle>`);
    const right = plot.sx(c.mph) < plot.R - 110;
    bits.push(`<text x="${plot.sx(c.mph) + (right ? 12 : -12)}"
      y="${py - 10}" font-size="12" font-weight="600"
      text-anchor="${right ? "start" : "end"}" fill="var(--ink)"
      stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
      >p = ${fmt(pOf(c.mph), 3)}</text>`);

    svg.innerHTML = bits.join("");
  }

  function drawKey(host) {
    const dot = (inner) =>
      `<svg width="16" height="16" viewBox="0 0 16 16">${inner}</svg>`;
    host.innerHTML = [
      `<span>${dot(`<circle cx="8" cy="8" r="5.2"
        fill="var(--accent)"></circle>`)} was serious</span>`,
      `<span>${dot(`<rect x="3" y="3" width="10" height="10" rx="1.5"
        fill="var(--brand)"></rect>`)} was slight</span>`,
      `<span>${dot(`<circle cx="8" cy="8" r="6" fill="none"
        stroke="var(--warn)" stroke-width="2.2"></circle>`)}
        the threshold calls this one wrong</span>`,
      `<span>${dot(`<line x1="1" y1="8" x2="15" y2="8" stroke="var(--ink)"
        stroke-width="2.4"></line>`)} the fitted curve</span>`,
    ].join("");
  }

  /* ------------------------------------------------------------ the panels */

  function drawEquation(head, body, frame, t) {
    const c = CRASHES[frame.row];
    const z = zOf(c.mph);
    const p = pOf(c.mph);
    const called = p >= t ? 1 : 0;
    const right = called === c.serious;

    head.innerHTML = `Record ${frame.row + 1} &middot; a ${c.mph} mph road,
      ${c.veh} vehicle${c.veh === 1 ? "" : "s"}`;

    const rows = [
      eqRow([["z", "lhs"], ["=", "op"], "w&times;x + b", ["=", "op"],
             `${Wt}&times;${c.mph} ${B < 0 ? "&minus;" : "+"} ${
               Math.abs(B)}`, ["=", "op"], [fmt(z, 3), "out"]]),
      eqRow([["p", "lhs"], ["=", "op"], "1 / (1 + e<sup>&minus;z</sup>)",
             ["=", "op"], `1 / (1 + e<sup>${fmt(-z, 3)}</sup>)`,
             ["=", "op"], [fmt(p, 3), "out"]]),
    ];

    const verdict = `
      <div class="mw-verdict">
        <span class="said">p = ${fmt(p, 3)} ${p >= t ? "&ge;" : "&lt;"}
          ${fmt(t)}</span>
        <span class="said">called ${called ? "serious" : "slight"}</span>
        <span class="said">really ${c.serious ? "serious" : "slight"}</span>
        <span class="mw-chip ${right ? "ok" : (c.serious ? "bad" : "warn")}">${
          right ? "right" : c.serious ? "a serious one missed"
            : "a false alarm"}</span>
      </div>`;

    body.innerHTML = eqTable(rows) + verdict + `
      <p class="mw-sub">
        The model produced <code>${fmt(p, 3)}</code> and stopped there. Turning
        that into the word &ldquo;${called ? "serious" : "slight"}&rdquo;
        took a second decision &mdash; the threshold &mdash; which is yours,
        not the model's.
      </p>`;
  }

  function drawMatrix(host, t) {
    const m = tally(t);
    host.innerHTML = `
      <table class="mw-matrix">
        <thead><tr>
          <th></th><th>called slight</th><th>called serious</th>
        </tr></thead>
        <tbody>
          <tr>
            <th>really serious</th>
            <td class="cell ${m.fn ? "miss" : "hit"}">${m.fn}</td>
            <td class="cell hit">${m.tp}</td>
          </tr>
          <tr>
            <th>really slight</th>
            <td class="cell hit">${m.tn}</td>
            <td class="cell ${m.fp ? "miss" : "hit"}">${m.fp}</td>
          </tr>
        </tbody>
      </table>
      <p class="mw-sub">
        The two orange cells are the two kinds of mistake. You can trade one
        for the other, but you cannot get rid of both.
      </p>`;
  }

  function drawStats(host, t) {
    const m = tally(t);
    host.innerHTML = `
      <div class="mw-stat"><b>${pct(m.accuracy, 1)}</b>accuracy</div>
      <div class="mw-stat ${m.fn > 2 ? "warn" : "good"}">
        <b>${pct(m.recall, 1)}</b>of the serious ones found</div>
      <div class="mw-stat"><b>${pct(m.precision, 1)}</b>of the flags were real</div>
      <div class="mw-stat ${m.fn ? "accent" : "good"}">
        <b>${m.fn}</b>serious collisions missed</div>
      <div class="mw-stat"><b>${pct(BASELINE, 1)}</b>
        accuracy from saying "never serious"</div>`;
  }

  function drawTable(host, frame, t) {
    const rows = CRASHES.map((c, i) => {
      const p = pOf(c.mph);
      const called = p >= t ? 1 : 0;
      const ok = called === c.serious;
      return `<tr${i === frame.row ? ' class="now"' : ""}>
        <td class="idx">${i + 1}</td>
        <td class="n">${c.mph}</td>
        <td class="n">${fmt(p, 3)}</td>
        <td>${called ? "serious" : "slight"}</td>
        <td>${c.serious ? "serious" : "slight"}</td>
        <td class="mark ${ok ? "right" : "wrong"}">${
          ok ? "&#10003;" : "&#10007;"}</td>
      </tr>`;
    }).join("");

    host.innerHTML = `
      <table class="mw-data">
        <colgroup>
          <col style="width:8%"><col style="width:14%"><col style="width:18%">
          <col style="width:23%"><col style="width:23%"><col style="width:14%">
        </colgroup>
        <thead><tr>
          <th></th><th title="speed limit, mph">mph</th>
          <th title="the model's probability">p</th>
          <th>called</th><th>really was</th><th></th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
  }

  /* ---------------------------------------------------------- the narration */

  function story(frame, t) {
    const c = CRASHES[frame.row];
    const p = pOf(c.mph);
    const called = p >= t ? 1 : 0;
    const m = tally(t);

    let text = `A collision on a <b>${c.mph} mph</b> road. The model puts the
      chance it was serious at <b>${fmt(p, 3)}</b>, which the threshold of
      ${fmt(t)} turns into &ldquo;${called ? "serious" : "slight"}&rdquo;.
      It really was ${c.serious ? "serious" : "slight"}.`;

    if (m.fn === 0) {
      text += ` At this threshold nothing serious is missed &mdash; but
        ${m.fp} slight collision${m.fp === 1 ? " is" : "s are"} being flagged
        that should not be.`;
    } else if (m.tp === 0) {
      text += ` <b>At this threshold the model never says serious at all.</b>
        It is still ${pct(m.accuracy, 1)} accurate, because most collisions
        are slight. That number is worth nothing.`;
    } else {
      text += ` Across all 24: ${pct(m.accuracy, 1)} accurate, <b>${m.fn}
        serious collision${m.fn === 1 ? "" : "s"} missed</b> and ${m.fp}
        false alarm${m.fp === 1 ? "" : "s"}.`;
    }
    return text;
  }

  /* ----------------------------------------------------------------- wiring */

  const svg = document.getElementById("lg-chart");
  const keyHost = document.getElementById("lg-key");
  const statsHost = document.getElementById("lg-stats");
  const eqHead = document.getElementById("lg-eq-head");
  const eqBody = document.getElementById("lg-eq");
  const matrixHost = document.getElementById("lg-matrix");
  const tableHost = document.getElementById("lg-table");
  const storyHost = document.getElementById("lg-story");
  const thrPick = document.getElementById("lg-thr");
  const curvePick = document.getElementById("lg-curve");

  const threshold = () => Number(thrPick.value);
  const frames = CRASHES.map((c, i) => ({ row: i }));

  const stepper = W.createStepper({
    root,
    els: W.controls("lg"),
    frames,
    group: (frame) => `${CRASHES[frame.row].mph} mph`,
    marked: (frame) => (pOf(CRASHES[frame.row].mph) >= threshold() ? 1 : 0)
      !== CRASHES[frame.row].serious,
    tickLabel: (frame) => {
      const c = CRASHES[frame.row];
      return `${c.mph} mph, really ${c.serious ? "serious" : "slight"}`;
    },
    countText: (frame, i, all) => `record <b>${i + 1}</b> of ${all.length}`,
    render(frame) {
      const t = threshold();
      drawFigure(svg, frame, t, curvePick.checked);
      drawKey(keyHost);
      drawStats(statsHost, t);
      drawEquation(eqHead, eqBody, frame, t);
      drawMatrix(matrixHost, t);
      drawTable(tableHost, frame, t);
      storyHost.innerHTML = story(frame, t);
    },
  });

  function sync() {
    document.getElementById("lg-thr-out").textContent = fmt(threshold());
    stepper.repaint();
  }
  thrPick.addEventListener("input", sync);
  curvePick.addEventListener("change", sync);
  sync();
})();
