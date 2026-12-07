/* The perceptron learning rule, as a stepper you can walk in both ways.

   The run is built into frames up front — see widget-kit.js for why.
   This file holds the model, the figure and the panels; the kit holds the
   buttons, the strip and the keyboard.

   SWJTU x ITS Leeds — Computing with AI
*/

(function perceptron() {
  "use strict";

  const W = window.ModelWidget;
  const root = document.getElementById("pw");
  if (!root || !W) return;

  const { fmt, paren, escape, tidy, eqRow, eqTable } = W;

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

  /* -------------------------------------------------------------- the run */

  function buildTrace(eta, includeOdd) {
    const roads = includeOdd ? ROADS.concat([ODD]) : ROADS;
    let w1 = START.w1, w2 = START.w2, b = START.b;

    const frames = [{
      step: 0, pass: 1, row: -1, w1, w2, b, moved: false,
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
          step: frames.length, pass, row: i, z, yhat, correct, before,
          w1, w2, b, moved: !correct, wrongInPass: wrong,
          endOfPass: i === roads.length - 1,
        });
      }
      if (wrong === 0) converged = true;
    }

    return { frames, roads, eta, converged, passes, includeOdd };
  }

  const label = (y) => (y > 0 ? "+1" : "-1");
  const word = (y) => (y > 0 ? "motorway" : "city street");

  /* --------------------------------------------------------------- figure */

  /* The bottom of the drawn range sits below zero so a road with no
     junctions is not cut in half by the axis. */
  const plot = W.createPlot({
    w: 560, h: 448, left: 62, right: 544, top: 22, bottom: 372,
    xDomain: [0, 13], yDomain: [-0.7, 10.2],
  });
  const XT = [0, 2, 4, 6, 8, 10, 12];
  const YT = [0, 2, 4, 6, 8, 10];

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
    bits.push(plot.defs());

    const inner = [];

    /* Both sides of the line, shaded and named, so "which side means what"
       never has to be worked out from the legend. */
    const plus = W.clipHalf(plot.rect(), w1, w2, b);
    const minus = W.clipHalf(plot.rect(), -w1, -w2, -b);
    if (plus.length) {
      inner.push(`<polygon points="${plot.points(plus)}" fill="var(--brand)"
        opacity="0.12"></polygon>`);
    }
    if (minus.length) {
      inner.push(`<polygon points="${plot.points(minus)}" fill="var(--accent)"
        opacity="0.09"></polygon>`);
    }

    inner.push(plot.grid(XT, YT));

    // Where the line was before this step, when this step moved it.
    if (frame.moved && frame.before) {
      const g = W.lineInRect(plot.x0, plot.y0, plot.x1, plot.y1,
        frame.before.w1, frame.before.w2, frame.before.b);
      if (g) {
        inner.push(`<line x1="${plot.sx(g.x1)}" y1="${plot.sy(g.y1)}"
          x2="${plot.sx(g.x2)}" y2="${plot.sy(g.y2)}" stroke="var(--ink-faint)"
          stroke-width="1.8" stroke-dasharray="6 5" opacity="0.85"></line>`);
      }
    }

    const line = W.lineInRect(plot.x0, plot.y0, plot.x1, plot.y1, w1, w2, b);
    if (line) {
      const a = `x1="${plot.sx(line.x1)}" y1="${plot.sy(line.y1)}"
        x2="${plot.sx(line.x2)}" y2="${plot.sy(line.y2)}"`;
      inner.push(`<line ${a} stroke="var(--page)" stroke-width="5.5"
        opacity="0.85"></line>`);
      inner.push(`<line ${a} stroke="var(--ink)" stroke-width="2.4"></line>`);
    }

    const screen = roads.map((r) => [plot.sx(r.x1), plot.sy(r.x2)]);
    const z = (x, y) => w1 * x + w2 * y + b;
    inner.push(plot.text(plot.cornerLabel((x, y) => z(x, y) > 0, screen),
      "motorway side", "var(--brand)"));
    inner.push(plot.text(plot.cornerLabel((x, y) => z(x, y) < 0, screen),
      "city street side", "var(--accent)"));

    bits.push(plot.clipped(inner.join("")));

    bits.push(plot.axes({
      xTicks: XT, yTicks: YT,
      xSub: (v) => `${v * 10} km/h`,
      xLabel: "x&#8321; &mdash; average speed (tens of km/h)",
      yLabel: "x&#8322; &mdash; junctions per km",
    }));

    roads.forEach((r, i) => {
      const cx = plot.sx(r.x1);
      const cy = plot.sy(r.x2);
      if ((z(r.x1, r.x2) >= 0 ? 1 : -1) !== r.y) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="10.5" fill="none"
          stroke="var(--warn)" stroke-width="2.4"></circle>`);
      }
      bits.push(marker(r, cx, cy, i === frame.row ? 7.5 : 5.6,
        r.odd ? ' stroke-dasharray="3 2"' : ""));
    });

    if (frame.row >= 0) {
      const r = roads[frame.row];
      const cx = plot.sx(r.x1);
      const cy = plot.sy(r.x2);
      bits.push(`<circle class="mw-halo" cx="${cx}" cy="${cy}" r="13"
        fill="none" stroke="var(--ink)" stroke-width="1.8"></circle>`);
      const right = cx < plot.R - 130;
      bits.push(`<text x="${cx + (right ? 19 : -19)}" y="${cy - 14}"
        font-size="12" font-weight="600"
        text-anchor="${right ? "start" : "end"}" fill="var(--ink)"
        stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
        >${escape(r.short)}</text>`);
    }

    svg.innerHTML = bits.join("");
  }

  function drawKey(host, includeOdd) {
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
    host.innerHTML = parts.join("");
  }

  /* --------------------------------------------------- the arithmetic panel */

  function drawEquation(head, body, trace, frame) {
    if (frame.row < 0) {
      head.textContent = "The guess it starts from";
      body.innerHTML = eqTable([
        eqRow([["w&#8321;", "lhs"], ["=", "op"], fmt(frame.w1)]),
        eqRow([["w&#8322;", "lhs"], ["=", "op"], fmt(frame.w2)]),
        eqRow([["b", "lhs"], ["=", "op"], fmt(frame.b)]),
      ]) + `<p class="mw-sub">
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

    const sum = eqTable([
      eqRow([["z", "lhs"], ["=", "op"], "w&#8321;&times;x&#8321;", ["+", "op"],
             "w&#8322;&times;x&#8322;", ["+", "op"], "b", ["", "op"], ""], "sym"),
      eqRow([["", "lhs"], ["=", "op"], `${paren(be.w1)}&times;${r.x1}`,
             ["+", "op"], `${paren(be.w2)}&times;${r.x2}`, ["+", "op"],
             paren(be.b), ["", "op"], ""]),
      eqRow([["", "lhs"], ["=", "op"], paren(t1), ["+", "op"], paren(t2),
             ["+", "op"], paren(be.b), ["=", "op"], [fmt(frame.z), "out"]]),
    ]);

    const verdict = `
      <div class="mw-verdict">
        <span class="said">&#375; = ${label(frame.yhat)}
          &nbsp;(z ${frame.z >= 0 ? "&ge; 0" : "&lt; 0"})</span>
        <span class="said">y = ${ys} &nbsp;(${word(r.y)})</span>
        <span class="mw-chip ${frame.correct ? "ok" : "bad"}">${
          frame.correct ? "right &mdash; leave it alone"
            : "wrong &mdash; move the line"}</span>
      </div>`;

    let update;
    if (frame.correct) {
      update = `<h4 class="mw-head">What the rule does</h4>` + eqTable([
        eqRow([["w&#8321;", "lhs"], ["=", "op"], fmt(frame.w1), ["", "op"],
               "unchanged"], "quiet"),
        eqRow([["w&#8322;", "lhs"], ["=", "op"], fmt(frame.w2), ["", "op"],
               "unchanged"], "quiet"),
        eqRow([["b", "lhs"], ["=", "op"], fmt(frame.b), ["", "op"],
               "unchanged"], "quiet"),
      ]) + `<p class="mw-sub">
          The sum was already on the correct side, so the rule does not fire.
          A perceptron is moved by its mistakes and by nothing else.
        </p>`;
    } else {
      const row = (sym, expr, before, mult, after) => eqRow([
        [sym, "lhs"], ["&larr;", "op"], [expr, "drop-small"],
        ["=", "op drop-small"],
        `${paren(before)} + ${eta}&times;(${ys})${mult}`,
        ["=", "op"], [fmt(after), "moved"],
      ]);
      update = `<h4 class="mw-head">What the rule does</h4>` + eqTable([
        eqRow([["", "lhs"], ["", "op"], ["rule", "drop-small"],
               ["", "op drop-small"], "the numbers", ["", "op"], "now"], "sym"),
        row("w&#8321;", "w&#8321; + &eta;&middot;y&middot;x&#8321;",
            be.w1, `&times;${r.x1}`, frame.w1),
        row("w&#8322;", "w&#8322; + &eta;&middot;y&middot;x&#8322;",
            be.w2, `&times;${r.x2}`, frame.w2),
        row("b", "b + &eta;&middot;y", be.b, "", frame.b),
      ], "mw-upd") + `<p class="mw-sub">
          Every weight moves in the direction that would have made
          <code>z</code> come out ${r.y > 0 ? "higher" : "lower"} for this
          road. In the figure, the dashed line is where it was a moment ago.
        </p>`;
    }

    body.innerHTML = `${sum}${verdict}<hr class="mw-rule">${update}`;
  }

  /* --------------------------------------------------------- the data table */

  function drawTable(host, trace, frame) {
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
        <td class="mark ${ok ? "right" : "wrong"}">${
          ok ? "&#10003;" : "&#10007;"}</td>
      </tr>`;
    }).join("");

    host.innerHTML = `
      <table class="mw-data">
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
    let text = frame.correct
      ? `<b>${escape(r.full)}</b> was already on the right side of the line,
         so nothing moves.`
      : `<b>${escape(r.full)}</b> is a ${word(r.y)}, but the sum came out
         ${fmt(frame.z)}, so the model said ${word(frame.yhat)}. The rule
         fires and the line swings from the dashed position to the solid one.`;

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
  const storyHost = document.getElementById("pw-story");
  const etaPick = document.getElementById("pw-eta");
  const oddPick = document.getElementById("pw-odd");

  let trace = buildTrace(Number(etaPick.value), oddPick.checked);

  const stepper = W.createStepper({
    root,
    els: W.controls("pw"),
    frames: trace.frames,
    group: (frame) => (frame.row < 0 ? "start" : `p${frame.pass}`),
    marked: (frame) => frame.moved,
    tickLabel: (frame, i) => (frame.row < 0 ? "The starting guess"
      : `Step ${i}, pass ${frame.pass}, road ${frame.row + 1}${
        frame.moved ? ", the line moved" : ", no change"}`),
    countText: (frame, i, frames) => `step <b>${i}</b> of ${
      frames.length - 1} &middot; pass <b>${frame.pass}</b> of ${
      trace.passes}${trace.converged ? "" : " (never settles)"}`,
    render(frame, i) {
      drawFigure(svg, trace, frame);
      drawEquation(eqHead, eqBody, trace, frame);
      drawTable(tableHost, trace, frame);
      storyHost.innerHTML = story(trace, frame, i);
    },
  });

  function rebuild() {
    trace = buildTrace(Number(etaPick.value), oddPick.checked);
    drawKey(keyHost, trace.includeOdd);
    stepper.rebuild(trace.frames, 0);
  }

  etaPick.addEventListener("change", rebuild);
  oddPick.addEventListener("change", rebuild);

  drawKey(keyHost, trace.includeOdd);
})();
