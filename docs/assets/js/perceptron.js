/* The perceptron learning rule, as a stepper you can walk in both directions.

   Everything is precomputed. Pressing "Step" does not run the algorithm —
   the whole run is built up front into an array of frames, and the controls
   only move an index along it. That is what makes stepping backwards exact
   rather than approximate: there is no state to undo.

   One frame is one road being looked at. Frame 0 is the starting guess,
   before anything has happened.

   SWJTU x ITS Leeds — Computing with AI
*/

(function perceptron() {
  "use strict";

  const host = document.getElementById("pw");
  if (!host) return;

  /* ------------------------------------------------------------- the data */

  /* x1 is average speed in tens of km/h, x2 is junctions per kilometre.
     Speed is divided by ten so the two features sit on a similar scale —
     otherwise speed would dominate the sum simply by being a bigger
     number, which is a real problem and not the one being taught here. */

  const ROADS = [
    { short: "Ring road",      full: "Chengdu third ring road", x1: 11, x2: 2, y:  1 },
    { short: "Renmin South",   full: "Renmin South Road",       x1:  4, x2: 7, y: -1 },
    { short: "Airport expwy",  full: "Airport expressway",      x1:  9, x2: 1, y:  1 },
    { short: "Kehua North",    full: "Kehua North Road",        x1:  3, x2: 8, y: -1 },
    { short: "Tianfu Ave",     full: "Tianfu Avenue north",     x1:  7, x2: 4, y:  1 },
    { short: "Jinxiu Rd",      full: "Jinxiu Road",             x1:  6, x2: 5, y: -1 },
    { short: "Shuangliu link", full: "Shuangliu airport link",  x1: 10, x2: 0, y:  1 },
    { short: "Chunxi Rd",      full: "Chunxi Road",             x1:  2, x2: 9, y: -1 },
  ];

  /* Almost the same two numbers as the ring road, opposite label. Whatever
     really separates them is not in the data, so no line can do it. */
  const ODD = {
    short: "Chenglong Rd", full: "Chenglong Road", x1: 10, x2: 2, y: -1, odd: true,
  };

  /* A deliberately wrong starting guess: w1 negative says "fast means city
     street". Starting from zero instead would converge in two updates and
     would make the learning rate meaningless. */
  const START = { w1: -0.6, w2: 0.3, b: -0.3 };

  const MAX_PASSES = 14;

  /* ------------------------------------------------------------ the run */

  const tidy = (v) => Math.round(v * 1e6) / 1e6;

  function buildTrace(eta, includeOdd) {
    const roads = includeOdd ? ROADS.concat([ODD]) : ROADS;
    let w1 = START.w1, w2 = START.w2, b = START.b;

    const frames = [{
      step: 0, pass: 1, row: -1,
      w1, w2, b, moved: false,
      wrongInPass: 0, endOfPass: false,
    }];

    let converged = false;
    let passes = 0;

    for (let pass = 1; pass <= MAX_PASSES && !converged; pass += 1) {
      let wrong = 0;
      passes = pass;
      for (let i = 0; i < roads.length; i += 1) {
        const r = roads[i];
        const before = { w1, w2, b };
        const z = tidy(w1 * r.x1 + w2 * r.x2 + b);
        const yhat = z >= 0 ? 1 : -1;
        const correct = yhat === r.y;

        if (!correct) {
          wrong += 1;
          w1 = tidy(w1 + eta * r.y * r.x1);
          w2 = tidy(w2 + eta * r.y * r.x2);
          b = tidy(b + eta * r.y);
        }

        frames.push({
          step: frames.length, pass, row: i,
          z, yhat, correct, before,
          w1, w2, b, moved: !correct,
          wrongInPass: wrong,
          endOfPass: i === roads.length - 1,
        });
      }
      if (wrong === 0) converged = true;
    }

    return { frames, roads, eta, converged, passes, includeOdd };
  }

  /* ------------------------------------------------------------ formatting */

  function fmt(v) {
    const n = Math.abs(v) < 5e-7 ? 0 : v;
    const s = n.toFixed(2);
    return s === "-0.00" ? "0.00" : s;
  }
  const paren = (v) => (v < 0 ? `(${fmt(v)})` : fmt(v));
  const label = (y) => (y > 0 ? "+1" : "-1");
  const word = (y) => (y > 0 ? "motorway" : "city street");

  function escape(text) {
    return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* --------------------------------------------------------------- figure */

  const FIG = { w: 560, h: 448, L: 62, R: 544, T: 22, B: 372 };
  /* The drawn range is a little wider than the data on the bottom edge, so
     that a road with no junctions is not cut in half by the axis. */
  const DOM = { x0: 0, x1: 13, y0: -0.7, y1: 10.2, xMax: 13, yMax: 10 };
  const sx = (v) => FIG.L
    + ((v - DOM.x0) / (DOM.x1 - DOM.x0)) * (FIG.R - FIG.L);
  const sy = (v) => FIG.B
    - ((v - DOM.y0) / (DOM.y1 - DOM.y0)) * (FIG.B - FIG.T);

  /* The polygon covering the side of the line where sign * z > 0, as a
     quadrilateral far larger than the plot, clipped by the plot rectangle. */
  function halfPlane(w1, w2, b, sign) {
    const norm = Math.hypot(w1, w2);
    if (norm < 1e-9) {
      // No line at all: the whole plane is one answer, decided by b alone.
      const all = (b >= 0 ? 1 : -1) === sign;
      return all
        ? `${sx(DOM.x0)},${sy(DOM.y0)} ${sx(DOM.x1)},${sy(DOM.y0)} ` +
          `${sx(DOM.x1)},${sy(DOM.y1)} ${sx(DOM.x0)},${sy(DOM.y1)}`
        : "";
    }
    // Foot of the perpendicular from the middle of the plot onto the line.
    const cx = (DOM.x0 + DOM.x1) / 2, cy = (DOM.y0 + DOM.y1) / 2;
    const t = (w1 * cx + w2 * cy + b) / (norm * norm);
    const p = [cx - t * w1, cy - t * w2];
    // Along the line, and across it towards the positive side.
    const dir = [-w2 / norm, w1 / norm];
    const out = [(sign * w1) / norm, (sign * w2) / norm];
    const BIG = 400;
    const pts = [
      [p[0] - BIG * dir[0], p[1] - BIG * dir[1]],
      [p[0] + BIG * dir[0], p[1] + BIG * dir[1]],
      [p[0] + BIG * dir[0] + BIG * out[0], p[1] + BIG * dir[1] + BIG * out[1]],
      [p[0] - BIG * dir[0] + BIG * out[0], p[1] - BIG * dir[1] + BIG * out[1]],
    ];
    return pts.map((q) => `${sx(q[0])},${sy(q[1])}`).join(" ");
  }

  function boundaryLine(w1, w2, b) {
    const norm = Math.hypot(w1, w2);
    if (norm < 1e-9) return null;
    const cx = (DOM.x0 + DOM.x1) / 2, cy = (DOM.y0 + DOM.y1) / 2;
    const t = (w1 * cx + w2 * cy + b) / (norm * norm);
    const p = [cx - t * w1, cy - t * w2];
    const dir = [-w2 / norm, w1 / norm];
    const BIG = 400;
    return {
      x1: sx(p[0] - BIG * dir[0]), y1: sy(p[1] - BIG * dir[1]),
      x2: sx(p[0] + BIG * dir[0]), y2: sy(p[1] + BIG * dir[1]),
    };
  }

  /* Put each region's name in the plot corner that is furthest into it, so
     the labels never sit on top of the line. */
  function regionLabels(w1, w2, b, roads) {
    const corners = [
      { x1: DOM.x0, x2: DOM.y1, px: FIG.L + 12, py: FIG.T + 20, anchor: "start" },
      { x1: DOM.x1, x2: DOM.y1, px: FIG.R - 12, py: FIG.T + 20, anchor: "end" },
      { x1: DOM.x0, x2: DOM.y0, px: FIG.L + 12, py: FIG.B - 14, anchor: "start" },
      { x1: DOM.x1, x2: DOM.y0, px: FIG.R - 12, py: FIG.B - 14, anchor: "end" },
    ];
    // How far the nearest road sits from this corner, on screen.
    const clearance = (c) => Math.min(...roads.map((r) =>
      Math.hypot(sx(r.x1) - c.px, sy(r.x2) - c.py)));
    const scored = corners.map((c) => ({
      ...c, z: w1 * c.x1 + w2 * c.x2 + b, clear: clearance(c),
    }));

    const pick = (sign) => {
      const inside = scored.filter((c) => sign * c.z > 0);
      if (!inside.length) return null;
      // Deepest into the region, but never within a marker's width of a road.
      const roomy = inside.filter((c) => c.clear > 70);
      const from = roomy.length ? roomy : inside;
      return from.reduce((a, c) => (c.clear > a.clear ? c : a), from[0]);
    };

    const hi = pick(1);
    const lo = pick(-1);
    const out = [];
    if (hi) out.push({ c: hi, text: "motorway side", fill: "var(--brand)" });
    if (lo && lo !== hi) {
      out.push({ c: lo, text: "city street side", fill: "var(--accent)" });
    }
    return out;
  }

  function marker(r, cx, cy, size, extra) {
    if (r.y > 0) {
      return `<circle cx="${cx}" cy="${cy}" r="${size}" fill="var(--brand)"
        stroke="var(--page)" stroke-width="1.4"${extra || ""}></circle>`;
    }
    const s = size * 1.78;
    return `<rect x="${cx - s / 2}" y="${cy - s / 2}" width="${s}" height="${s}"
      rx="1.5" fill="var(--accent)" stroke="var(--page)"
      stroke-width="1.4"${extra || ""}></rect>`;
  }

  function drawFigure(svg, trace, frame) {
    const { w1, w2, b } = frame;
    const roads = trace.roads;
    const bits = [];

    bits.push(`<title id="pw-chart-title">Speed against junction density for
      ${roads.length} roads, with the line the perceptron currently uses to
      tell motorways from city streets.</title>`);

    bits.push(`<defs><clipPath id="pw-clip"><rect x="${FIG.L}" y="${FIG.T}"
      width="${FIG.R - FIG.L}" height="${FIG.B - FIG.T}"></rect></clipPath></defs>`);

    /* --- the two regions, the gridlines, and the line itself --- */
    const inner = [];
    const plus = halfPlane(w1, w2, b, 1);
    const minus = halfPlane(w1, w2, b, -1);
    if (plus) {
      inner.push(`<polygon points="${plus}" fill="var(--brand)"
        opacity="0.12"></polygon>`);
    }
    if (minus) {
      inner.push(`<polygon points="${minus}" fill="var(--accent)"
        opacity="0.09"></polygon>`);
    }

    for (let v = 0; v <= DOM.xMax; v += 1) {
      inner.push(`<line x1="${sx(v)}" y1="${FIG.T}" x2="${sx(v)}" y2="${FIG.B}"
        stroke="var(--rule)" stroke-width="${v % 2 ? 0.6 : 1}"
        opacity="${v % 2 ? 0.5 : 0.85}"></line>`);
    }
    for (let v = 0; v <= DOM.yMax; v += 1) {
      inner.push(`<line x1="${FIG.L}" y1="${sy(v)}" x2="${FIG.R}" y2="${sy(v)}"
        stroke="var(--rule)" stroke-width="${v % 2 ? 0.6 : 1}"
        opacity="${v % 2 ? 0.5 : 0.85}"></line>`);
    }

    // Where the line was before this step, when this step moved it.
    if (frame.moved && frame.before) {
      const ghost = boundaryLine(frame.before.w1, frame.before.w2, frame.before.b);
      if (ghost) {
        inner.push(`<line x1="${ghost.x1}" y1="${ghost.y1}" x2="${ghost.x2}"
          y2="${ghost.y2}" stroke="var(--ink-faint)" stroke-width="1.8"
          stroke-dasharray="6 5" opacity="0.85"></line>`);
      }
    }

    const line = boundaryLine(w1, w2, b);
    if (line) {
      inner.push(`<line x1="${line.x1}" y1="${line.y1}" x2="${line.x2}"
        y2="${line.y2}" stroke="var(--page)" stroke-width="5.5"
        opacity="0.85"></line>`);
      inner.push(`<line x1="${line.x1}" y1="${line.y1}" x2="${line.x2}"
        y2="${line.y2}" stroke="var(--ink)" stroke-width="2.4"></line>`);
    }

    for (const r of regionLabels(w1, w2, b, roads)) {
      inner.push(`<text x="${r.c.px}" y="${r.c.py}" font-size="12" font-weight="600"
        text-anchor="${r.c.anchor}" fill="${r.fill}" opacity="0.9"
        stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
        >${r.text}</text>`);
    }

    bits.push(`<g clip-path="url(#pw-clip)">${inner.join("")}</g>`);

    /* --- axes --- */
    bits.push(`<line x1="${FIG.L}" y1="${FIG.B}" x2="${FIG.R}" y2="${FIG.B}"
      stroke="var(--ink-faint)" stroke-width="1.2"></line>`);
    bits.push(`<line x1="${FIG.L}" y1="${FIG.T}" x2="${FIG.L}" y2="${FIG.B}"
      stroke="var(--ink-faint)" stroke-width="1.2"></line>`);

    for (let v = 0; v <= DOM.xMax; v += 2) {
      bits.push(`<line x1="${sx(v)}" y1="${FIG.B}" x2="${sx(v)}"
        y2="${FIG.B + 5}" stroke="var(--ink-faint)" stroke-width="1.2"></line>`);
      bits.push(`<text x="${sx(v)}" y="${FIG.B + 19}" font-size="11.5"
        font-family="var(--mono)" text-anchor="middle"
        fill="var(--ink-soft)">${v}</text>`);
      bits.push(`<text x="${sx(v)}" y="${FIG.B + 32}" font-size="9.5"
        text-anchor="middle" fill="var(--ink-faint)">${v * 10} km/h</text>`);
    }
    bits.push(`<text x="${(FIG.L + FIG.R) / 2}" y="${FIG.B + 54}" font-size="12"
      text-anchor="middle" fill="var(--ink-soft)">x&#8321; &mdash; average speed
      (tens of km/h)</text>`);

    for (let v = 0; v <= DOM.yMax; v += 2) {
      bits.push(`<line x1="${FIG.L - 5}" y1="${sy(v)}" x2="${FIG.L}"
        y2="${sy(v)}" stroke="var(--ink-faint)" stroke-width="1.2"></line>`);
      bits.push(`<text x="${FIG.L - 10}" y="${sy(v) + 4}" font-size="11.5"
        font-family="var(--mono)" text-anchor="end"
        fill="var(--ink-soft)">${v}</text>`);
    }
    bits.push(`<text transform="translate(18,${(FIG.T + FIG.B) / 2}) rotate(-90)"
      font-size="12" text-anchor="middle" fill="var(--ink-soft)">x&#8322;
      &mdash; junctions per km</text>`);

    /* --- the roads --- */
    const current = frame.row >= 0 ? roads[frame.row] : null;

    roads.forEach((r, i) => {
      const cx = sx(r.x1);
      const cy = sy(r.x2);
      const z = w1 * r.x1 + w2 * r.x2 + b;
      const wrong = (z >= 0 ? 1 : -1) !== r.y;
      if (wrong) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="10.5" fill="none"
          stroke="var(--warn)" stroke-width="2.4"></circle>`);
      }
      bits.push(marker(r, cx, cy, i === frame.row ? 7.5 : 5.6,
        r.odd ? ' stroke-dasharray="3 2"' : ""));
    });

    if (current) {
      const cx = sx(current.x1);
      const cy = sy(current.x2);
      bits.push(`<circle class="pw-halo" cx="${cx}" cy="${cy}" r="13"
        fill="none" stroke="var(--ink)" stroke-width="1.8"></circle>`);
      const right = cx < FIG.R - 130;
      bits.push(`<text x="${cx + (right ? 19 : -19)}" y="${cy - 14}"
        font-size="12" font-weight="600"
        text-anchor="${right ? "start" : "end"}" fill="var(--ink)"
        stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
        >${escape(current.short)}</text>`);
    }

    svg.innerHTML = bits.join("");
  }

  /* ------------------------------------------------------------- the key */

  function drawKey(host2, includeOdd) {
    const dot = (inner) =>
      `<svg width="16" height="16" viewBox="0 0 16 16">${inner}</svg>`;
    const parts = [
      `<span>${dot(`<circle cx="8" cy="8" r="5.2" fill="var(--brand)"></circle>`)}
        motorway (y = +1)</span>`,
      `<span>${dot(`<rect x="3" y="3" width="10" height="10" rx="1.5"
        fill="var(--accent)"></rect>`)} city street (y = &minus;1)</span>`,
      `<span>${dot(`<circle cx="8" cy="8" r="6" fill="none"
        stroke="var(--warn)" stroke-width="2.2"></circle>`)}
        the model gets this one wrong</span>`,
      `<span>${dot(`<line x1="1" y1="8" x2="15" y2="8" stroke="var(--ink)"
        stroke-width="2.4"></line>`)} the line now</span>`,
      `<span>${dot(`<line x1="1" y1="8" x2="15" y2="8"
        stroke="var(--ink-faint)" stroke-width="1.8"
        stroke-dasharray="4 3"></line>`)} where it was before this step</span>`,
    ];
    if (includeOdd) {
      parts.push(`<span>${dot(`<rect x="3" y="3" width="10" height="10" rx="1.5"
        fill="var(--accent)" stroke="var(--page)" stroke-width="1.4"
        stroke-dasharray="3 2"></rect>`)} the awkward road</span>`);
    }
    host2.innerHTML = parts.join("");
  }

  /* --------------------------------------------------- the arithmetic panel */

  function eqRow(cells, cls) {
    return `<tr${cls ? ` class="${cls}"` : ""}>${
      cells.map(([text, c]) => `<td${c ? ` class="${c}"` : ""}>${text}</td>`)
        .join("")}</tr>`;
  }

  function drawEquation(head, body, trace, frame) {
    if (frame.row < 0) {
      head.textContent = "The guess it starts from";
      body.innerHTML = `
        <div class="pw-scroll"><table class="pw-eq"><tbody>
          ${eqRow([["w&#8321;", "lhs"], ["=", "op"], [fmt(frame.w1), ""]])}
          ${eqRow([["w&#8322;", "lhs"], ["=", "op"], [fmt(frame.w2), ""]])}
          ${eqRow([["b", "lhs"], ["=", "op"], [fmt(frame.b), ""]])}
        </tbody></table></div>
        <p class="pw-sub">
          Nothing has been learned yet. These three numbers were picked to be
          wrong: <code>w&#8321;</code> is negative, which says a <em>faster</em>
          road is more likely to be a city street. Press <b>Step</b> to look
          at the first road.
        </p>`;
      return;
    }

    const r = trace.roads[frame.row];
    const be = frame.before;
    const t1 = be.w1 * r.x1;
    const t2 = be.w2 * r.x2;
    const eta = trace.eta;
    const ys = label(r.y);

    head.innerHTML = `Step ${frame.step} &middot; pass ${frame.pass},
      road ${frame.row + 1}: ${escape(r.full)}`;

    const sum = `
      <table class="pw-eq"><tbody>
        ${eqRow([
          ["z", "lhs"], ["=", "op"], ["w&#8321;&times;x&#8321;", ""],
          ["+", "op"], ["w&#8322;&times;x&#8322;", ""], ["+", "op"],
          ["b", ""], ["", "op"], ["", ""],
        ], "sym")}
        ${eqRow([
          ["", "lhs"], ["=", "op"], [`${paren(be.w1)}&times;${r.x1}`, ""],
          ["+", "op"], [`${paren(be.w2)}&times;${r.x2}`, ""], ["+", "op"],
          [paren(be.b), ""], ["", "op"], ["", ""],
        ])}
        ${eqRow([
          ["", "lhs"], ["=", "op"], [paren(t1), ""], ["+", "op"],
          [paren(t2), ""], ["+", "op"], [paren(be.b), ""],
          ["=", "op"], [fmt(frame.z), "out"],
        ])}
      </tbody></table>`;

    const verdict = `
      <div class="pw-verdict">
        <span class="said">&#375; = ${label(frame.yhat)}
          &nbsp;(z ${frame.z >= 0 ? "&ge; 0" : "&lt; 0"})</span>
        <span class="said">y = ${ys} &nbsp;(${word(r.y)})</span>
        <span class="pw-chip ${frame.correct ? "ok" : "bad"}">${
          frame.correct ? "right &mdash; leave it alone" : "wrong &mdash; move the line"
        }</span>
      </div>`;

    let update;
    if (frame.correct) {
      update = `
        <h4 style="margin-top:0">What the rule does</h4>
        <table class="pw-eq"><tbody>
          ${eqRow([["w&#8321;", "lhs"], ["=", "op"], [fmt(frame.w1), ""],
                   ["", "op"], ["unchanged", ""]], "quiet")}
          ${eqRow([["w&#8322;", "lhs"], ["=", "op"], [fmt(frame.w2), ""],
                   ["", "op"], ["unchanged", ""]], "quiet")}
          ${eqRow([["b", "lhs"], ["=", "op"], [fmt(frame.b), ""],
                   ["", "op"], ["unchanged", ""]], "quiet")}
        </tbody></table>
        <p class="pw-sub">
          The sum was already on the correct side, so the rule does not fire.
          A perceptron is moved by its mistakes and by nothing else.
        </p>`;
    } else {
      const row = (sym, expr, before, mult, after) => eqRow([
        [sym, "lhs"], ["&larr;", "op"], [expr, ""], ["=", "op"],
        [`${paren(before)} + ${eta}&times;(${ys})${mult}`, ""],
        ["=", "op"], [fmt(after), "moved"],
      ]);
      update = `
        <h4 style="margin-top:0">What the rule does</h4>
        <table class="pw-eq pw-upd"><tbody>
          ${eqRow([["", "lhs"], ["", "op"], ["rule", ""], ["", "op"],
                   ["the numbers", ""], ["", "op"], ["now", ""]], "sym")}
          ${row("w&#8321;", "w&#8321; + &eta;&middot;y&middot;x&#8321;",
                be.w1, `&times;${r.x1}`, frame.w1)}
          ${row("w&#8322;", "w&#8322; + &eta;&middot;y&middot;x&#8322;",
                be.w2, `&times;${r.x2}`, frame.w2)}
          ${row("b", "b + &eta;&middot;y", be.b, "", frame.b)}
        </tbody></table>
        <p class="pw-sub">
          Every weight moves in the direction that would have made
          <code>z</code> come out ${r.y > 0 ? "higher" : "lower"} for this
          road. In the figure, the dashed line is where it was a moment ago.
        </p>`;
    }

    body.innerHTML = `<div class="pw-scroll">${sum}</div>${verdict}
      <hr class="pw-rule"><div class="pw-scroll">${update}</div>`;
  }

  /* --------------------------------------------------------- the data table */

  function drawTable(host2, trace, frame) {
    const { w1, w2, b } = frame;
    let wrong = 0;

    const rows = trace.roads.map((r, i) => {
      const z = tidy(w1 * r.x1 + w2 * r.x2 + b);
      const yhat = z >= 0 ? 1 : -1;
      const ok = yhat === r.y;
      if (!ok) wrong += 1;
      const cls = [i === frame.row ? "now" : "", r.odd ? "odd-row" : ""]
        .filter(Boolean).join(" ");
      return `<tr${cls ? ` class="${cls}"` : ""}>
        <td class="idx">${i + 1}</td>
        <td class="road" title="${escape(r.full)}">${escape(r.short)}</td>
        <td class="n">${r.x1}</td>
        <td class="n">${r.x2}</td>
        <td class="n">${label(r.y)}</td>
        <td class="n">${fmt(z)}</td>
        <td class="n">${label(yhat)}</td>
        <td class="mark ${ok ? "right" : "wrong"}">${ok ? "&#10003;" : "&#10007;"}</td>
      </tr>`;
    }).join("");

    host2.innerHTML = `
      <table class="pw-data">
        <colgroup>
          <col style="width:6%"><col style="width:30%">
          <col style="width:9%"><col style="width:9%"><col style="width:10%">
          <col style="width:15%"><col style="width:11%"><col style="width:10%">
        </colgroup>
        <thead><tr>
          <th></th>
          <th>road</th>
          <th title="average speed, in tens of km/h">x&#8321;</th>
          <th title="junctions per kilometre">x&#8322;</th>
          <th title="the true answer">y</th>
          <th title="the weighted sum, with the weights as they stand now">z</th>
          <th title="what the model says">&#375;</th>
          <th></th>
        </tr></thead>
        <tbody>${rows}</tbody>
        <tfoot><tr><td colspan="8">
          <b>${wrong} of ${trace.roads.length}</b> wrong at this step.
          x&#8321; is speed in tens of km/h, x&#8322; is junctions per km,
          y = +1 motorway and &minus;1 city street.
        </td></tr></tfoot>
      </table>`;
  }

  /* ------------------------------------------------------------- the strip */

  function drawStrip(host2, trace, index) {
    const groups = [];
    groups.push(`<div class="pass"><span>start</span>
      <button class="pw-tick${index === 0 ? " now" : ""}" data-i="0"
        aria-label="The starting guess"></button></div>`);

    let pass = 0;
    let open = [];
    const flush = () => {
      if (!open.length) return;
      groups.push(`<div class="pass"><span>p${pass}</span>${open.join("")}</div>`);
      open = [];
    };

    for (let i = 1; i < trace.frames.length; i += 1) {
      const f = trace.frames[i];
      if (f.pass !== pass) { flush(); pass = f.pass; }
      const cls = ["pw-tick"];
      if (f.moved) cls.push("update");
      if (i > index) cls.push("future");
      if (i === index) cls.push("now");
      open.push(`<button class="${cls.join(" ")}" data-i="${i}"
        aria-label="Step ${i}, pass ${f.pass}, road ${f.row + 1}${
          f.moved ? ", the line moved" : ", no change"}"></button>`);
    }
    flush();
    host2.innerHTML = groups.join("");
  }

  /* ---------------------------------------------------------- the narration */

  function story(trace, frame, index) {
    const last = index === trace.frames.length - 1;

    if (frame.row < 0) {
      return `Nothing has happened yet. Because <code>w&#8321;</code> starts
        negative, the model currently believes a faster road is a
        <em>city street</em> &mdash; so most of the motorways are on the
        wrong side of the line, ringed in orange.`;
    }

    const r = trace.roads[frame.row];
    let text;
    if (frame.correct) {
      text = `<b>${escape(r.full)}</b> was already on the right side of the
        line, so nothing moves.`;
    } else {
      text = `<b>${escape(r.full)}</b> is a ${word(r.y)}, but the sum came out
        ${fmt(frame.z)}, so the model said ${word(frame.yhat)}. The rule
        fires and the line swings from the dashed position to the solid one.`;
    }

    if (frame.endOfPass && frame.wrongInPass > 0 && !last) {
      text += ` End of pass ${frame.pass}: ${frame.wrongInPass} road${
        frame.wrongInPass === 1 ? "" : "s"} wrong, so there is another pass
        to come.`;
    }

    if (last && trace.converged) {
      text += ` <b>A whole pass with no mistakes, so it stops here.</b> Every
        road is on the correct side &mdash; but notice how little room
        Tianfu Ave has. Nothing in the rule asked for a comfortable line,
        only a line that works.`;
    } else if (last && !trace.converged) {
      text += ` <b>${MAX_PASSES} passes, and pass ${frame.pass} still got
        ${frame.wrongInPass} roads wrong.</b> It will never stop: no straight
        line can put Chenglong Rd and the ring road on opposite sides, so one
        of them is always wrong, and a wrong road always moves the weights.
        The widget gives up here. The algorithm would not.`;
    }
    return text;
  }

  /* ----------------------------------------------------------------- wiring */

  const svg = document.getElementById("pw-chart");
  const keyHost = document.getElementById("pw-key");
  const eqHead = document.getElementById("pw-eq-head");
  const eqBody = document.getElementById("pw-eq");
  const tableHost = document.getElementById("pw-table");
  const stripHost = document.getElementById("pw-strip");
  const storyHost = document.getElementById("pw-story");
  const countHost = document.getElementById("pw-count");

  const btnStart = document.getElementById("pw-start");
  const btnBack = document.getElementById("pw-back");
  const btnStep = document.getElementById("pw-step");
  const btnPlay = document.getElementById("pw-play");
  const btnEnd = document.getElementById("pw-end");
  const etaPick = document.getElementById("pw-eta");
  const oddPick = document.getElementById("pw-odd");

  let trace = buildTrace(Number(etaPick.value), oddPick.checked);
  let index = 0;
  let timer = null;

  function stopPlaying() {
    if (timer) { clearInterval(timer); timer = null; }
    btnPlay.textContent = "Play";
    btnPlay.setAttribute("aria-pressed", "false");
  }

  function render() {
    const frame = trace.frames[index];
    const atEnd = index === trace.frames.length - 1;

    drawFigure(svg, trace, frame);
    drawEquation(eqHead, eqBody, trace, frame);
    drawTable(tableHost, trace, frame);
    drawStrip(stripHost, trace, index);
    storyHost.innerHTML = story(trace, frame, index);

    countHost.innerHTML = `step <b>${index}</b> of ${
      trace.frames.length - 1} &middot; pass <b>${frame.pass}</b> of ${
      trace.passes}${trace.converged ? "" : " (never settles)"}`;

    btnStart.disabled = index === 0;
    btnBack.disabled = index === 0;
    btnStep.disabled = atEnd;
    btnEnd.disabled = atEnd;
    btnPlay.disabled = atEnd;
    if (atEnd) stopPlaying();
  }

  function go(to) {
    const n = trace.frames.length - 1;
    index = Math.max(0, Math.min(n, to));
    render();
  }

  function rebuild() {
    stopPlaying();
    trace = buildTrace(Number(etaPick.value), oddPick.checked);
    index = 0;
    drawKey(keyHost, trace.includeOdd);
    render();
  }

  btnStart.addEventListener("click", () => { stopPlaying(); go(0); });
  btnBack.addEventListener("click", () => { stopPlaying(); go(index - 1); });
  btnStep.addEventListener("click", () => { stopPlaying(); go(index + 1); });
  btnEnd.addEventListener("click", () => {
    stopPlaying();
    go(trace.frames.length - 1);
  });

  btnPlay.addEventListener("click", () => {
    if (timer) { stopPlaying(); return; }
    btnPlay.textContent = "Pause";
    btnPlay.setAttribute("aria-pressed", "true");
    timer = setInterval(() => {
      if (index >= trace.frames.length - 1) { stopPlaying(); return; }
      go(index + 1);
    }, 900);
  });

  stripHost.addEventListener("click", (event) => {
    const tick = event.target.closest(".pw-tick");
    if (!tick) return;
    stopPlaying();
    go(Number(tick.dataset.i));
  });

  etaPick.addEventListener("change", rebuild);
  oddPick.addEventListener("change", rebuild);

  host.addEventListener("keydown", (event) => {
    const keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
    if (!keys.includes(event.key)) return;
    if (event.target.matches("select, input")) return;
    event.preventDefault();
    stopPlaying();
    if (event.key === "ArrowRight") go(index + 1);
    if (event.key === "ArrowLeft") go(index - 1);
    if (event.key === "Home") go(0);
    if (event.key === "End") go(trace.frames.length - 1);
  });

  drawKey(keyHost, trace.includeOdd);
  render();
})();
