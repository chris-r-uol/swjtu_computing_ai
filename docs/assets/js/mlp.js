/* Two layers, and what the second one buys you.

   This widget is about what an architecture can REPRESENT, not about
   training: the weights are the sliders. The perceptron page covers
   learning, and notebook 06 covers gradient descent. Keeping the two apart
   is deliberate — the usual confusion is believing a network succeeds
   because it was trained harder, when in fact a single perceptron cannot
   express this answer at any setting of its weights.

   SWJTU x ITS Leeds — Computing with AI
*/

(function mlp() {
  "use strict";

  const W = window.ModelWidget;
  const root = document.getElementById("mp");
  if (!root || !W) return;

  const { fmt, escape, tidy, eqRow, eqTable } = W;

  /* ------------------------------------------------------------- the data */

  /* Both flows are in hundreds of vehicles per hour. Signals are the right
     treatment for a BAND of total flow: below it a priority junction copes,
     above it signals seize up and you need a roundabout or a flyover. */
  const JUNCTIONS = [
    { short: "Yihuan/Kehua",  full: "Yihuan Road at Kehua",        x1: 3,  x2: 1,  y: -1 },
    { short: "Wuhou Ci St",   full: "Wuhou Ci Street",             x1: 5,  x2: 2,  y: -1 },
    { short: "Qingyang Gong", full: "Qingyang Gong",               x1: 2,  x2: 3,  y: -1 },
    { short: "Dongmen Br",    full: "Dongmen Bridge",              x1: 6,  x2: 1,  y: -1 },
    { short: "Renmin/Shunan", full: "Renmin Road at Shuangnan",    x1: 7,  x2: 4,  y:  1 },
    { short: "Yulin cross",   full: "Yulin crossroads",            x1: 9,  x2: 5,  y:  1 },
    { short: "Tianfu/Jinxiu", full: "Tianfu Avenue at Jinxiu",     x1: 12, x2: 3,  y:  1 },
    { short: "Hongpailou",    full: "Hongpailou",                  x1: 8,  x2: 8,  y:  1 },
    { short: "Shawan/Erhuan", full: "Shawan at the second ring",   x1: 11, x2: 7,  y:  1 },
    { short: "Caoshi St",     full: "Caoshi Street",               x1: 6,  x2: 6,  y:  1 },
    { short: "Erhuan/Jiuyan", full: "Second ring at Jiuyan Bridge", x1: 16, x2: 8, y: -1 },
    { short: "Chenghua vdt",  full: "Chenghua viaduct",            x1: 14, x2: 12, y: -1 },
    { short: "Sanhuan/Cy",    full: "Third ring at Chengyu",       x1: 18, x2: 6,  y: -1 },
    { short: "Longtan ic",    full: "Longtan interchange",         x1: 13, x2: 9,  y: -1 },
  ];

  /* Found by brute force over every direction and offset, in the script
     kept with this page's working. Quoted in the prose, so if the data
     changes this number has to be recomputed. */
  const BEST_LINE = 10;

  const word = (y) => (y > 0 ? "signals" : "no signals");
  const label = (y) => (y > 0 ? "+1" : "-1");

  /* ------------------------------------------------------------ the model */

  function settings() {
    return {
      layers: Number(document.getElementById("mp-mode").value),
      lo: Number(document.getElementById("mp-lo").value),
      hi: Number(document.getElementById("mp-hi").value),
      tilt: Number(document.getElementById("mp-tilt").value),
    };
  }

  const total = (j, s) => tidy(j.x1 + s.tilt * j.x2);

  function run(j, s) {
    const t = total(j, s);
    if (s.layers === 1) {
      const yhat = tidy(t - s.lo) >= 0 ? 1 : -1;
      return { t, yhat, h1: null, h2: null };
    }
    const h1 = tidy(t - s.lo) >= 0 ? 1 : -1;
    const h2 = tidy(s.hi - t) >= 0 ? 1 : -1;
    const yhat = h1 + h2 - 1 >= 0 ? 1 : -1;
    return { t, yhat, h1, h2 };
  }

  const score = (s) =>
    JUNCTIONS.filter((j) => run(j, s).yhat === j.y).length;

  /* --------------------------------------------------------------- figure */

  const plot = W.createPlot({
    w: 560, h: 448, left: 62, right: 544, top: 22, bottom: 372,
    xDomain: [0, 20], yDomain: [-0.8, 14],
  });
  const XT = [0, 4, 8, 12, 16, 20];
  const YT = [0, 2, 4, 6, 8, 10, 12, 14];

  function marker(j, cx, cy, size) {
    if (j.y > 0) {
      return `<circle cx="${cx}" cy="${cy}" r="${size}" fill="var(--brand)"
        stroke="var(--page)" stroke-width="1.4"></circle>`;
    }
    const s = size * 1.78;
    return `<rect x="${cx - s / 2}" y="${cy - s / 2}" width="${s}"
      height="${s}" rx="1.5" fill="var(--accent)" stroke="var(--page)"
      stroke-width="1.4"></rect>`;
  }

  function drawFigure(svg, frame, s) {
    const bits = [];
    bits.push(`<title id="mp-chart-title">Major road flow against minor road
      flow for 14 junctions, with the region the network currently says
      needs signals.</title>`);
    bits.push(plot.defs());

    const inner = [];
    /* The line x1 + tilt*x2 = c, as a half-plane a*x + b*y + c >= 0. */
    const above = (c) => [1, s.tilt, -c];
    const below = (c) => [-1, -s.tilt, c];

    const fill = (poly, colour, opacity) => (poly.length > 2
      ? `<polygon points="${plot.points(poly)}" fill="${colour}"
         opacity="${opacity}"></polygon>` : "");

    if (s.layers === 1) {
      inner.push(fill(W.clipHalf(plot.rect(), ...above(s.lo)),
        "var(--brand)", 0.12));
      inner.push(fill(W.clipHalf(plot.rect(), ...below(s.lo)),
        "var(--accent)", 0.09));
    } else {
      const band = W.clipHalf(W.clipHalf(plot.rect(), ...above(s.lo)),
        ...below(s.hi));
      inner.push(fill(band, "var(--brand)", 0.14));
      inner.push(fill(W.clipHalf(plot.rect(), ...below(s.lo)),
        "var(--accent)", 0.09));
      inner.push(fill(W.clipHalf(plot.rect(), ...above(s.hi)),
        "var(--accent)", 0.09));
    }

    inner.push(plot.grid(XT, YT));

    /* One dashed line per hidden neuron, named, so the link between a
       neuron and a line is never in doubt. */
    const edge = (c, name) => {
      const g = W.lineInRect(plot.x0, plot.y0, plot.x1, plot.y1,
        1, s.tilt, -c);
      if (!g) return "";
      const x1 = plot.sx(g.x1), y1 = plot.sy(g.y1);
      const x2 = plot.sx(g.x2), y2 = plot.sy(g.y2);
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"
          stroke="var(--page)" stroke-width="5" opacity="0.8"></line>
        <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="var(--ink)"
          stroke-width="2.2" stroke-dasharray="7 4"></line>
        <text x="${mx + 14}" y="${my - 8}" font-size="12.5" font-weight="700"
          fill="var(--ink)" stroke="var(--page)" stroke-width="3.5"
          paint-order="stroke">${name}</text>`;
    };
    inner.push(edge(s.lo, s.layers === 1 ? "the cut-off" : "h&#8321;"));
    if (s.layers === 2) inner.push(edge(s.hi, "h&#8322;"));

    const screen = JUNCTIONS.map((j) => [plot.sx(j.x1), plot.sy(j.x2)]);
    const says = (x, y) => run({ x1: x, x2: y }, s).yhat;
    inner.push(plot.text(plot.cornerLabel((x, y) => says(x, y) > 0, screen),
      "signals", "var(--brand)"));
    inner.push(plot.text(plot.cornerLabel((x, y) => says(x, y) < 0, screen),
      "no signals", "var(--accent)"));

    bits.push(plot.clipped(inner.join("")));

    bits.push(plot.axes({
      xTicks: XT, yTicks: YT,
      xSub: (v) => `${v * 100}/h`,
      xLabel: "x&#8321; &mdash; major road flow (hundreds of veh/h)",
      yLabel: "x&#8322; &mdash; minor road flow (hundreds)",
    }));

    JUNCTIONS.forEach((j, i) => {
      const cx = plot.sx(j.x1);
      const cy = plot.sy(j.x2);
      if (run(j, s).yhat !== j.y) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="10.5" fill="none"
          stroke="var(--warn)" stroke-width="2.4"></circle>`);
      }
      bits.push(marker(j, cx, cy, i === frame.row ? 7.5 : 5.6));
    });

    const j = JUNCTIONS[frame.row];
    const cx = plot.sx(j.x1);
    const cy = plot.sy(j.x2);
    bits.push(`<circle class="mw-halo" cx="${cx}" cy="${cy}" r="13"
      fill="none" stroke="var(--ink)" stroke-width="1.8"></circle>`);
    const right = cx < plot.R - 150;
    bits.push(`<text x="${cx + (right ? 19 : -19)}" y="${cy - 14}"
      font-size="12" font-weight="600"
      text-anchor="${right ? "start" : "end"}" fill="var(--ink)"
      stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
      >${escape(j.short)}</text>`);

    svg.innerHTML = bits.join("");
  }

  function drawKey(host, s) {
    const dot = (inner) =>
      `<svg width="16" height="16" viewBox="0 0 16 16">${inner}</svg>`;
    const parts = [
      `<span>${dot(`<circle cx="8" cy="8" r="5.2"
        fill="var(--brand)"></circle>`)} needs signals (y = +1)</span>`,
      `<span>${dot(`<rect x="3" y="3" width="10" height="10" rx="1.5"
        fill="var(--accent)"></rect>`)} does not (y = &minus;1)</span>`,
      `<span>${dot(`<circle cx="8" cy="8" r="6" fill="none"
        stroke="var(--warn)" stroke-width="2.2"></circle>`)}
        the network gets this one wrong</span>`,
      `<span>${dot(`<line x1="1" y1="8" x2="15" y2="8" stroke="var(--ink)"
        stroke-width="2.2" stroke-dasharray="5 3"></line>`)} ${
        s.layers === 1 ? "the cut-off" : "one hidden neuron, one line"}</span>`,
    ];
    host.innerHTML = parts.join("");
  }

  /* ------------------------------------------------- the network diagram */

  function drawNet(svg, j, s, out) {
    const node = (x, y, r, fillCol, strokeCol) =>
      `<circle cx="${x}" cy="${y}" r="${r}" fill="${fillCol}"
        stroke="${strokeCol}" stroke-width="1.8"></circle>`;
    const text = (x, y, t, size, weight, fill) =>
      `<text x="${x}" y="${y}" font-size="${size}" font-weight="${
        weight}" text-anchor="middle" fill="${fill}">${t}</text>`;
    const wire = (x1, y1, x2, y2, carried) =>
      `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${
        carried === null ? "var(--panel-edge)"
          : carried > 0 ? "var(--brand)" : "var(--accent)"
      }" stroke-width="${carried === null ? 1.4 : 2.4}"
      opacity="${carried === null ? 1 : 0.85}"></line>`;

    const bits = [`<title id="mp-net-title">The network, with this
      junction's numbers flowing through it.</title>`];
    const colour = (v) => (v > 0 ? "var(--brand)" : "var(--accent)");

    const xIn = 48;
    const xHid = 210;
    const xOut = 360;

    if (s.layers === 1) {
      bits.push(wire(xIn + 22, 45, xOut - 24, 75, null));
      bits.push(wire(xIn + 22, 105, xOut - 24, 75, null));
      bits.push(node(xIn, 45, 22, "var(--panel)", "var(--panel-edge)"));
      bits.push(node(xIn, 105, 22, "var(--panel)", "var(--panel-edge)"));
      bits.push(text(xIn, 43, "x&#8321;", 11, 600, "var(--ink-faint)"));
      bits.push(text(xIn, 57, String(j.x1), 13, 700, "var(--ink)"));
      bits.push(text(xIn, 103, "x&#8322;", 11, 600, "var(--ink-faint)"));
      bits.push(text(xIn, 117, String(j.x2), 13, 700, "var(--ink)"));
      bits.push(node(xOut, 75, 24, "var(--page)", colour(out.yhat)));
      bits.push(text(xOut, 73, "&#375;", 11, 600, "var(--ink-faint)"));
      bits.push(text(xOut, 88, W.signed(out.yhat), 14, 700, colour(out.yhat)));
      bits.push(text(210, 60, "one neuron, one line", 11, 500,
        "var(--ink-faint)"));
      bits.push(text(210, 128, "no hidden layer", 11, 500,
        "var(--ink-faint)"));
      svg.innerHTML = bits.join("");
      return;
    }

    bits.push(wire(xIn + 22, 45, xHid - 22, 38, null));
    bits.push(wire(xIn + 22, 45, xHid - 22, 112, null));
    bits.push(wire(xIn + 22, 105, xHid - 22, 38, null));
    bits.push(wire(xIn + 22, 105, xHid - 22, 112, null));
    bits.push(wire(xHid + 22, 38, xOut - 24, 75, out.h1));
    bits.push(wire(xHid + 22, 112, xOut - 24, 75, out.h2));

    bits.push(node(xIn, 45, 22, "var(--panel)", "var(--panel-edge)"));
    bits.push(node(xIn, 105, 22, "var(--panel)", "var(--panel-edge)"));
    bits.push(text(xIn, 43, "x&#8321;", 11, 600, "var(--ink-faint)"));
    bits.push(text(xIn, 57, String(j.x1), 13, 700, "var(--ink)"));
    bits.push(text(xIn, 103, "x&#8322;", 11, 600, "var(--ink-faint)"));
    bits.push(text(xIn, 117, String(j.x2), 13, 700, "var(--ink)"));

    bits.push(node(xHid, 38, 22, "var(--page)", colour(out.h1)));
    bits.push(text(xHid, 36, "h&#8321;", 11, 600, "var(--ink-faint)"));
    bits.push(text(xHid, 50, W.signed(out.h1), 13, 700, colour(out.h1)));
    bits.push(node(xHid, 112, 22, "var(--page)", colour(out.h2)));
    bits.push(text(xHid, 110, "h&#8322;", 11, 600, "var(--ink-faint)"));
    bits.push(text(xHid, 124, W.signed(out.h2), 13, 700, colour(out.h2)));

    bits.push(node(xOut, 75, 24, "var(--page)", colour(out.yhat)));
    bits.push(text(xOut, 73, "&#375;", 11, 600, "var(--ink-faint)"));
    bits.push(text(xOut, 88, W.signed(out.yhat), 14, 700, colour(out.yhat)));

    bits.push(text(xHid, 12, "enough traffic?", 10.5, 500, "var(--ink-faint)"));
    bits.push(text(xHid, 148, "few enough?", 10.5, 500, "var(--ink-faint)"));
    bits.push(text(xOut, 26, "both?", 10.5, 500, "var(--ink-faint)"));

    svg.innerHTML = bits.join("");
  }

  /* ----------------------------------------------------- the arithmetic */

  function drawEquation(head, body, j, s, out) {
    head.innerHTML = `Junction: ${escape(j.full)}`;
    const correct = out.yhat === j.y;

    const rows = [
      eqRow([["t", "lhs"], ["=", "op"], "x&#8321; + tilt&times;x&#8322;",
             ["=", "op"], `${j.x1} + ${s.tilt}&times;${j.x2}`,
             ["=", "op"], [fmt(out.t), "out"]]),
    ];

    if (s.layers === 1) {
      rows.push(eqRow([["&#375;", "lhs"], ["=", "op"],
        "sign(t &minus; cut-off)", ["=", "op"],
        `sign(${fmt(out.t)} &minus; ${fmt(s.lo, 1)})`, ["=", "op"],
        [W.signed(out.yhat), "out"]]));
    } else {
      rows.push(eqRow([["h&#8321;", "lhs"], ["=", "op"],
        "sign(t &minus; lower)", ["=", "op"],
        `sign(${fmt(out.t)} &minus; ${fmt(s.lo, 1)})`, ["=", "op"],
        [W.signed(out.h1), out.h1 > 0 ? "good" : "moved"]]));
      rows.push(eqRow([["h&#8322;", "lhs"], ["=", "op"],
        "sign(upper &minus; t)", ["=", "op"],
        `sign(${fmt(s.hi, 1)} &minus; ${fmt(out.t)})`, ["=", "op"],
        [W.signed(out.h2), out.h2 > 0 ? "good" : "moved"]]));
      rows.push(eqRow([["&#375;", "lhs"], ["=", "op"],
        "sign(h&#8321; + h&#8322; &minus; 1)", ["=", "op"],
        `sign(${W.signed(out.h1)} ${W.signed(out.h2)} &minus; 1)`,
        ["=", "op"], [W.signed(out.yhat), "out"]]));
    }

    const verdict = `
      <div class="mw-verdict">
        <span class="said">&#375; = ${W.signed(out.yhat)}
          &nbsp;(${word(out.yhat)})</span>
        <span class="said">y = ${label(j.y)} &nbsp;(${word(j.y)})</span>
        <span class="mw-chip ${correct ? "ok" : "bad"}">${
          correct ? "right" : "wrong"}</span>
      </div>`;

    const note = s.layers === 1
      ? `<p class="mw-sub">One neuron, one comparison, one line. There is
         nowhere in this calculation for "but not too much" to live.</p>`
      : `<p class="mw-sub">The output neuron never sees the flows at all.
         It sees two answers, <code>${W.signed(out.h1)}</code> and
         <code>${W.signed(out.h2)}</code>, and combines them. That is the
         only thing a second layer does.</p>`;

    body.innerHTML = eqTable(rows) + verdict + note;
  }

  /* ------------------------------------------------------------ the table */

  function drawTable(host, frame, s) {
    let wrong = 0;
    const rows = JUNCTIONS.map((j, i) => {
      const out = run(j, s);
      const ok = out.yhat === j.y;
      if (!ok) wrong += 1;
      return `<tr${i === frame.row ? ' class="now"' : ""}>
        <td class="idx">${i + 1}</td>
        <td class="road" title="${escape(j.full)}">${escape(j.short)}</td>
        <td class="n">${j.x1}</td>
        <td class="n">${j.x2}</td>
        <td class="n">${fmt(out.t)}</td>
        <td class="n">${label(j.y)}</td>
        <td class="n">${W.signed(out.yhat)}</td>
        <td class="mark ${ok ? "right" : "wrong"}">${
          ok ? "&#10003;" : "&#10007;"}</td>
      </tr>`;
    }).join("");

    host.innerHTML = `
      <table class="mw-data">
        <colgroup>
          <col style="width:6%"><col style="width:28%">
          <col style="width:9%"><col style="width:9%"><col style="width:12%">
          <col style="width:10%"><col style="width:16%"><col style="width:10%">
        </colgroup>
        <thead><tr>
          <th></th><th>junction</th>
          <th title="major road flow, hundreds of veh/h">x&#8321;</th>
          <th title="minor road flow, hundreds of veh/h">x&#8322;</th>
          <th title="x1 plus tilt times x2">t</th>
          <th title="the right answer">y</th>
          <th title="what the network says">&#375;</th>
          <th></th>
        </tr></thead>
        <tbody>${rows}</tbody>
        <tfoot><tr><td colspan="8">
          <b>${JUNCTIONS.length - wrong} of ${JUNCTIONS.length}</b> right.
          y = +1 means signals are the right treatment. Both flows are in
          hundreds of vehicles per hour.
        </td></tr></tfoot>
      </table>`;
  }

  function drawStats(host, s) {
    const got = score(s);
    const perfect = got === JUNCTIONS.length;
    host.innerHTML = `
      <div class="mw-stat ${perfect ? "good" : "accent"}">
        <b>${got} / ${JUNCTIONS.length}</b>right now</div>
      <div class="mw-stat"><b>${BEST_LINE} / ${JUNCTIONS.length}</b>
        the best any single line can do</div>
      <div class="mw-stat"><b>${s.layers === 1 ? 1 : 3}</b>
        neurons in use</div>`;
  }

  /* ---------------------------------------------------------- the narration */

  function story(j, s, out) {
    const correct = out.yhat === j.y;
    const got = score(s);

    let text = `<b>${escape(j.full)}</b> carries ${j.x1 * 100} veh/h on the
      major road and ${j.x2 * 100} on the minor, so t = ${fmt(out.t)}. `;

    if (s.layers === 1) {
      text += correct
        ? `The single cut-off happens to get this one right.`
        : `The single cut-off gets it wrong, and no setting of the slider
           fixes that without breaking another junction.`;
      text += got >= BEST_LINE
        ? ` <b>You are at the ceiling: ${got} of ${JUNCTIONS.length}.</b>
            No straight line does better, at any angle. Switch to two
            layers.`
        : ` Score so far: ${got} of ${JUNCTIONS.length}. Keep dragging &mdash;
            you can reach ${BEST_LINE}, and no further.`;
      return text;
    }

    text += out.h1 > 0 && out.h2 > 0
      ? `Both neurons say yes &mdash; there is enough traffic to need
         signals and few enough for them to work &mdash; so the output is
         +1.`
      : out.h1 < 0
        ? `h&#8321; says no: there is not enough traffic here to justify
           signals. One no is enough, so the output is &minus;1.`
        : `h&#8322; says no: there is too much traffic for signals to cope.
           One no is enough, so the output is &minus;1.`;

    if (got === JUNCTIONS.length) {
      text += ` <b>All ${JUNCTIONS.length} right.</b> Two lines and an AND,
        where no single line could pass ${BEST_LINE}.`;
    } else {
      text += ` <b>${got} of ${JUNCTIONS.length} right.</b> Move the two
        edges until the band covers the circles and nothing else.`;
    }
    return text;
  }

  /* ----------------------------------------------------------------- wiring */

  const svg = document.getElementById("mp-chart");
  const net = document.getElementById("mp-net");
  const keyHost = document.getElementById("mp-key");
  const statsHost = document.getElementById("mp-stats");
  const eqHead = document.getElementById("mp-eq-head");
  const eqBody = document.getElementById("mp-eq");
  const tableHost = document.getElementById("mp-table");
  const storyHost = document.getElementById("mp-story");

  const modePick = document.getElementById("mp-mode");
  const loPick = document.getElementById("mp-lo");
  const hiPick = document.getElementById("mp-hi");
  const tiltPick = document.getElementById("mp-tilt");
  const hiLabel = document.getElementById("mp-hi-label");

  const frames = JUNCTIONS.map((j, i) => ({ row: i }));

  const stepper = W.createStepper({
    root,
    els: W.controls("mp"),
    frames,
    group: () => "junction",
    marked: (frame) => run(JUNCTIONS[frame.row], settings()).yhat
      !== JUNCTIONS[frame.row].y,
    tickLabel: (frame) => `${JUNCTIONS[frame.row].full}${
      run(JUNCTIONS[frame.row], settings()).yhat === JUNCTIONS[frame.row].y
        ? ", right" : ", wrong"}`,
    countText: (frame, i, all) =>
      `junction <b>${i + 1}</b> of ${all.length}`,
    render(frame) {
      const s = settings();
      const j = JUNCTIONS[frame.row];
      const out = run(j, s);
      drawFigure(svg, frame, s);
      drawNet(net, j, s, out);
      drawKey(keyHost, s);
      drawStats(statsHost, s);
      drawEquation(eqHead, eqBody, j, s, out);
      drawTable(tableHost, frame, s);
      storyHost.innerHTML = story(j, s, out);
    },
  });

  function syncControls() {
    const s = settings();
    document.getElementById("mp-lo-out").textContent = fmt(s.lo, 1);
    document.getElementById("mp-hi-out").textContent = fmt(s.hi, 1);
    document.getElementById("mp-tilt-out").textContent = fmt(s.tilt, 1);
    // With one layer there is no second neuron, so there is no second edge.
    hiPick.disabled = s.layers === 1;
    hiLabel.style.opacity = s.layers === 1 ? 0.4 : 1;
    document.querySelector('label[for="mp-lo"]').firstChild.textContent =
      s.layers === 1 ? "Cut-off " : "Lower edge ";
    stepper.repaint();
  }

  [modePick, loPick, hiPick, tiltPick].forEach((control) => {
    control.addEventListener("input", syncControls);
    control.addEventListener("change", syncControls);
  });

  syncControls();
})();
