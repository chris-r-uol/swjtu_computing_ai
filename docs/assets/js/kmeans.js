/* k-means, one half-step at a time.

   The whole point of this widget is that the algorithm is TWO steps, and
   that each one on its own is trivial. So a frame is half an iteration:
   either an assign step (colours change, centres do not) or an update step
   (centres move, colours do not). Stepping backwards across a pair is the
   only way to see which one caused the other, and that is why every frame
   is precomputed rather than simulated as you go.

   Nothing here is labelled. There is no accuracy, no confusion matrix and
   no right answer — only inertia, which is what the algorithm actually
   minimises, and which falls for ever as k grows.

   SWJTU x ITS Leeds — Computing with AI
*/

(function kmeans() {
  "use strict";

  const W = window.ModelWidget;
  const root = document.getElementById("km");
  if (!root || !W) return;

  const { fmt, escape, tidy, eqRow, eqTable } = W;

  /* ------------------------------------------------------------- the data */

  /* 36 road segments. x is average speed in tens of km/h, y is junctions
     per kilometre. There are three natural groups in here — fast roads,
     arterials and local streets — but NOTHING records that fact. It is not
     a label, it is not read by the algorithm, and the only reason you can
     see it is that two numbers happen to plot on a page. */
  const SEG = [
    [11.4, 0.4], [10.8, 1.1], [12.0, 0.2], [9.9, 0.9], [11.1, 1.6],
    [10.2, 0.3], [12.3, 1.0], [9.6, 1.8], [11.7, 0.7], [10.5, 2.0],
    [7.2, 3.6], [6.5, 4.4], [7.9, 3.1], [6.0, 5.0], [7.5, 4.8],
    [6.8, 3.9], [8.2, 4.2], [5.7, 4.1], [7.0, 5.4], [6.2, 3.3],
    [8.0, 5.1], [5.4, 4.7], [3.1, 7.4], [2.4, 8.6], [3.8, 6.8],
    [2.0, 9.3], [3.4, 8.1], [2.7, 7.0], [4.1, 7.7], [1.8, 8.0],
    [3.0, 9.0], [2.2, 6.6], [3.6, 9.5], [1.5, 7.2], [4.4, 8.4],
    [2.9, 6.2],
  ];

  /* Three fixed starts, chosen to make the point rather than at random: a
     helpful one, an awkward one, and a bad one. Which segments they are is
     an implementation detail — what matters is where they sit. */
  const SEEDS = {
    A: { pick: [0, 14, 28, 5, 20], blurb: "one centre in each group" },
    B: { pick: [9, 11, 13, 31, 2], blurb: "two centres in the same group" },
    C: { pick: [2, 3, 7, 1, 0], blurb: "every centre among the fast roads" },
  };

  const MAX_ITS = 12;
  const COLOURS = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)",
                   "var(--c5)"];
  const colour = (j) => COLOURS[j % COLOURS.length];
  const name = (i) => `segment ${i + 1}`;

  /* ------------------------------------------------------------ the model */

  const d2 = (p, c) => tidy((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2);

  function nearest(p, cent) {
    let best = 0;
    let bestD = d2(p, cent[0]);
    let second = Infinity;
    for (let j = 1; j < cent.length; j += 1) {
      const d = d2(p, cent[j]);
      if (d < bestD) { second = bestD; bestD = d; best = j; }
      else if (d < second) { second = d; }
    }
    return { at: best, d: bestD, margin: second - bestD };
  }

  const inertiaOf = (assign, cent) =>
    tidy(SEG.reduce((sum, p, i) => sum + d2(p, cent[assign[i]]), 0));

  function means(assign, cent) {
    return cent.map((c, j) => {
      const pts = SEG.filter((p, i) => assign[i] === j);
      if (!pts.length) return c.slice();   // an empty cluster stays put
      return [tidy(pts.reduce((s, p) => s + p[0], 0) / pts.length),
              tidy(pts.reduce((s, p) => s + p[1], 0) / pts.length)];
    });
  }

  /* Every frame carries the complete state it draws: the centres as they
     are at that moment, the assignment as it is at that moment, and the
     one calculation the panel shows. Nothing is recomputed on render. */
  function buildFrames(k, seedKey) {
    let cent = SEEDS[seedKey].pick.slice(0, k).map((i) => SEG[i].slice());
    let assign = null;
    const frames = [{
      kind: "init", it: 0, cent: cent.map((c) => c.slice()), assign: null,
      seeded: SEEDS[seedKey].pick.slice(0, k),
    }];

    for (let it = 1; it <= MAX_ITS; it += 1) {
      /* ---- assign */
      const next = SEG.map((p) => nearest(p, cent));
      const nextAssign = next.map((n) => n.at);
      const switched = SEG.map((p, i) => i)
        .filter((i) => assign === null || assign[i] !== nextAssign[i]);
      const changed = assign === null ? null : switched.length;

      /* The closest call is the interesting one to show the arithmetic
         for: it is where the method is least sure of itself. Prefer a
         point that just switched sides. */
      const pool = (changed === null || changed > 0)
        ? (changed === null ? SEG.map((p, i) => i) : switched)
        : SEG.map((p, i) => i);
      const focus = pool.reduce((a, i) =>
        (next[i].margin < next[a].margin ? i : a), pool[0]);

      assign = nextAssign;
      frames.push({
        kind: "assign", it,
        cent: cent.map((c) => c.slice()),
        assign: assign.slice(),
        changed, switched, focus,
        inertia: inertiaOf(assign, cent),
      });
      if (changed === 0) break;

      /* ---- update */
      const moved = means(assign, cent);
      const shift = moved.map((c, j) => tidy(Math.hypot(c[0] - cent[j][0],
                                                        c[1] - cent[j][1])));
      const far = shift.reduce((a, s, j) => (s > shift[a] ? j : a), 0);
      frames.push({
        kind: "update", it,
        cent: moved.map((c) => c.slice()),
        from: cent.map((c) => c.slice()),
        assign: assign.slice(),
        shift, focus: far,
        movedCount: shift.filter((s) => s > 1e-9).length,
        inertia: inertiaOf(assign, moved),
      });
      cent = moved;
    }

    const end = frames[frames.length - 1];
    return {
      frames, k, seedKey,
      settled: end.kind === "assign" && end.changed === 0,
      its: end.it,
      inertia: end.inertia,
    };
  }

  /* Inertia at every k from the same start, for the elbow. Computed, not
     quoted, so it cannot go stale if the data above is edited. */
  function elbow(seedKey) {
    const out = {};
    for (let k = 2; k <= 5; k += 1) out[k] = buildFrames(k, seedKey).inertia;
    return out;
  }

  /* --------------------------------------------------------------- figure */

  /* Deliberately near-square in DATA units: 486px across 13 units of speed
     and 418px across 11 units of junction density, which is 37.4 against
     38.0 pixels per unit. On a page about distance, a circle of equal
     distance has to look like a circle. */
  const plot = W.createPlot({
    w: 560, h: 520, left: 58, right: 544, top: 22, bottom: 440,
    xDomain: [0, 13], yDomain: [-0.4, 10.6],
  });
  const XT = [0, 2, 4, 6, 8, 10, 12];
  const YT = [0, 2, 4, 6, 8, 10];

  function centroidMark(cx, cy, col, dim) {
    const r = dim ? 7 : 9.5;
    const arm = r * 0.62;
    return `<circle cx="${cx}" cy="${cy}" r="${r}" fill="var(--page)"
        stroke="${col}" stroke-width="${dim ? 1.6 : 3}"
        stroke-dasharray="${dim ? "3 2.5" : ""}" opacity="${dim ? 0.8 : 1}">
      </circle>
      <line x1="${cx - arm}" y1="${cy}" x2="${cx + arm}" y2="${cy}"
        stroke="${col}" stroke-width="${dim ? 1.4 : 2.4}"
        opacity="${dim ? 0.8 : 1}"></line>
      <line x1="${cx}" y1="${cy - arm}" x2="${cx}" y2="${cy + arm}"
        stroke="${col}" stroke-width="${dim ? 1.4 : 2.4}"
        opacity="${dim ? 0.8 : 1}"></line>`;
  }

  function drawFigure(svg, frame, showLines) {
    const bits = [`<title id="km-chart-title">Average speed against
      junctions per kilometre for 36 road segments, coloured by the group
      k-means has put them in, with the group centres marked.</title>`];
    bits.push(plot.defs());
    bits.push(plot.clipped(plot.grid(XT, YT)));
    bits.push(plot.axes({
      xTicks: XT, yTicks: YT,
      xSub: (v) => `${v * 10} km/h`,
      xLabel: "average speed (tens of km/h)",
      yLabel: "junctions per km",
      yTitleX: 16,
    }));

    /* Thin spokes from each segment to the centre that owns it. They are
       what the inertia is the sum of, so they are worth seeing. */
    if (showLines && frame.assign) {
      const spokes = SEG.map((p, i) => {
        const c = frame.cent[frame.assign[i]];
        return `<line x1="${plot.sx(p[0])}" y1="${plot.sy(p[1])}"
          x2="${plot.sx(c[0])}" y2="${plot.sy(c[1])}"
          stroke="${colour(frame.assign[i])}" stroke-width="1"
          opacity="0.38"></line>`;
      });
      bits.push(plot.clipped(spokes.join("")));
    }

    /* On an update step, where each centre came from and where it went. */
    if (frame.kind === "update") {
      frame.from.forEach((c, j) => {
        if (frame.shift[j] <= 1e-9) return;
        bits.push(centroidMark(plot.sx(c[0]), plot.sy(c[1]), colour(j), true));
        bits.push(`<line x1="${plot.sx(c[0])}" y1="${plot.sy(c[1])}"
          x2="${plot.sx(frame.cent[j][0])}" y2="${plot.sy(frame.cent[j][1])}"
          stroke="${colour(j)}" stroke-width="2.2" opacity="0.75"
          stroke-dasharray="5 3"></line>`);
      });
    }

    SEG.forEach((p, i) => {
      const cx = plot.sx(p[0]);
      const cy = plot.sy(p[1]);
      const j = frame.assign === null ? null : frame.assign[i];
      const fill = j === null ? "var(--panel-edge)" : colour(j);
      const hot = frame.kind === "assign" && i === frame.focus;
      bits.push(`<circle cx="${cx}" cy="${cy}" r="${hot ? 6.8 : 5.2}"
        fill="${fill}" stroke="var(--page)" stroke-width="1.3"></circle>`);
      if (frame.kind === "assign" && frame.switched
          && frame.changed !== null && frame.switched.includes(i)) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="10" fill="none"
          stroke="var(--ink)" stroke-width="1.6" opacity="0.55"></circle>`);
      }
    });

    frame.cent.forEach((c, j) => {
      const hot = frame.kind === "update" && j === frame.focus;
      bits.push(centroidMark(plot.sx(c[0]), plot.sy(c[1]), colour(j), false));
      if (hot) {
        bits.push(`<circle class="mw-halo" cx="${plot.sx(c[0])}"
          cy="${plot.sy(c[1])}" r="15" fill="none" stroke="${colour(j)}"
          stroke-width="1.8"></circle>`);
      }
      bits.push(`<text x="${plot.sx(c[0])}" y="${plot.sy(c[1]) - 15}"
        font-size="11.5" font-weight="700" text-anchor="middle"
        fill="${colour(j)}" stroke="var(--page)" stroke-width="3.5"
        paint-order="stroke">${j + 1}</text>`);
    });

    if (frame.kind === "assign") {
      const p = SEG[frame.focus];
      const cx = plot.sx(p[0]);
      const cy = plot.sy(p[1]);
      bits.push(`<circle class="mw-halo" cx="${cx}" cy="${cy}" r="12"
        fill="none" stroke="var(--ink)" stroke-width="1.8"></circle>`);
      const right = cx < plot.R - 130;
      bits.push(`<text x="${cx + (right ? 17 : -17)}" y="${cy - 13}"
        font-size="11.5" font-weight="600"
        text-anchor="${right ? "start" : "end"}" fill="var(--ink)"
        stroke="var(--page)" stroke-width="3.5" paint-order="stroke"
        >${escape(name(frame.focus))}</text>`);
    }

    svg.innerHTML = bits.join("");
  }

  function drawKey(host, frame, k) {
    const dot = (inner) =>
      `<svg width="16" height="16" viewBox="0 0 16 16">${inner}</svg>`;
    const parts = [];
    for (let j = 0; j < k; j += 1) {
      parts.push(`<span>${dot(`<circle cx="8" cy="8" r="5"
        fill="${colour(j)}"></circle>`)} group ${j + 1}</span>`);
    }
    parts.push(`<span>${dot(`<circle cx="8" cy="8" r="5.6" fill="none"
      stroke="var(--ink-soft)" stroke-width="2.2"></circle>
      <line x1="4.6" y1="8" x2="11.4" y2="8" stroke="var(--ink-soft)"
        stroke-width="1.8"></line>
      <line x1="8" y1="4.6" x2="8" y2="11.4" stroke="var(--ink-soft)"
        stroke-width="1.8"></line>`)} a group's centre</span>`);
    if (frame.kind === "assign" && frame.changed) {
      parts.push(`<span>${dot(`<circle cx="8" cy="8" r="6.4" fill="none"
        stroke="var(--ink)" stroke-width="1.6"></circle>`)}
        just changed group</span>`);
    }
    host.innerHTML = parts.join("");
  }

  /* ----------------------------------------------------- the arithmetic */

  function drawEquation(head, body, frame, k) {
    if (frame.kind === "init") {
      head.innerHTML = "Where the centres start";
      const rows = frame.cent.map((c, j) => eqRow([
        [`centre ${j + 1}`, "lhs"], ["=", "op"],
        `(${fmt(c[0], 1)}, ${fmt(c[1], 1)})`,
      ]));
      body.innerHTML = eqTable(rows) + `
        <p class="mw-sub">Nothing has been assigned yet. These ${k} positions
        are the only input the algorithm has not worked out for itself
        &mdash; and as you will see, they decide the answer.</p>`;
      return;
    }

    if (frame.kind === "assign") {
      const i = frame.focus;
      const p = SEG[i];
      head.innerHTML = `Assign step &mdash; the closest call: ${
        escape(name(i))}`;
      const mine = frame.assign[i];
      const rows = [eqRow([["", "lhs"], ["", "op"], "(x &minus; cx)&sup2;",
        ["+", "op"], "(y &minus; cy)&sup2;", ["=", "op"], "d&sup2;"], "sym")];
      frame.cent.forEach((c, j) => {
        const dx = tidy(p[0] - c[0]);
        const dy = tidy(p[1] - c[1]);
        rows.push(eqRow([
          [`to centre ${j + 1}`, "lhs"], ["", "op"],
          `${W.paren(dx, 1)}&sup2;`, ["+", "op"], `${W.paren(dy, 1)}&sup2;`,
          ["=", "op"], [fmt(d2(p, c)), j === mine ? "good" : ""],
        ], j === mine ? "" : "quiet"));
      });
      body.innerHTML = eqTable(rows) + `
        <div class="mw-verdict">
          <span class="said">${escape(name(i))} = (${fmt(p[0], 1)},
            ${fmt(p[1], 1)})</span>
          <span class="mw-chip ok">joins group ${mine + 1}</span>
        </div>
        <p class="mw-sub">Every one of the 36 segments gets this same
        comparison, and the smallest number wins. ${
          frame.changed === null
            ? "This is the first time, so all 36 are new arrivals."
            : frame.changed === 0
              ? "This time not one segment changed its mind, which is what it means for k-means to have finished."
              : `This time <b>${frame.changed}</b> of them changed group.`
        } No distance here is ever compared with a label, because there
        isn't one.</p>`;
      return;
    }

    const j = frame.focus;
    const pts = SEG.filter((p, i) => frame.assign[i] === j);
    head.innerHTML = `Update step &mdash; the centre that moved furthest:
      group ${j + 1}`;
    const sumX = tidy(pts.reduce((s, p) => s + p[0], 0));
    const sumY = tidy(pts.reduce((s, p) => s + p[1], 0));
    const rows = [
      eqRow([["", "lhs"], ["", "op"], "sum", ["&divide;", "op"], "how many",
             ["=", "op"], "centre"], "sym"),
      eqRow([["x", "lhs"], ["", "op"], fmt(sumX, 1), ["&divide;", "op"],
             String(pts.length), ["=", "op"],
             [fmt(frame.cent[j][0]), "out"]]),
      eqRow([["y", "lhs"], ["", "op"], fmt(sumY, 1), ["&divide;", "op"],
             String(pts.length), ["=", "op"],
             [fmt(frame.cent[j][1]), "out"]]),
    ];
    body.innerHTML = eqTable(rows) + `
      <div class="mw-verdict">
        <span class="said">(${fmt(frame.from[j][0], 2)},
          ${fmt(frame.from[j][1], 2)}) &rarr; (${fmt(frame.cent[j][0], 2)},
          ${fmt(frame.cent[j][1], 2)})</span>
        <span class="mw-chip ${frame.shift[j] > 1e-9 ? "warn" : "flat"}">${
          frame.shift[j] > 1e-9
            ? `moved ${fmt(frame.shift[j])}`
            : "did not move"}</span>
      </div>
      <p class="mw-sub">That is the whole update: an average. ${
        frame.movedCount === 0
          ? "No centre moved at all, so the next assign step cannot change anything."
          : `<b>${frame.movedCount}</b> of the ${
              frame.cent.length} centres moved. Nothing was reassigned here
            &mdash; the colours are exactly as the previous step left
            them.`}</p>`;
  }

  /* ------------------------------------------------------------ the table */

  function drawTable(host, frame) {
    if (!frame.assign) {
      host.innerHTML = `<p class="mw-sub" style="margin-top:0">No segment
        belongs to anything yet. Take one step.</p>`;
      return;
    }
    const rows = frame.cent.map((c, j) => {
      const idx = SEG.map((p, i) => i).filter((i) => frame.assign[i] === j);
      const within = tidy(idx.reduce((s, i) => s + d2(SEG[i], c), 0));
      return `<tr>
        <td class="idx"><svg width="11" height="11" viewBox="0 0 11 11"
          ><circle cx="5.5" cy="5.5" r="5" fill="${colour(j)}"></circle></svg
          ></td>
        <td class="road">group ${j + 1}</td>
        <td class="n">${idx.length}</td>
        <td class="n">${fmt(c[0])}</td>
        <td class="n">${fmt(c[1])}</td>
        <td class="n">${fmt(within, 1)}</td>
      </tr>`;
    }).join("");

    host.innerHTML = `
      <table class="mw-data">
        <colgroup>
          <col style="width:8%"><col style="width:28%">
          <col style="width:14%"><col style="width:16%">
          <col style="width:16%"><col style="width:18%">
        </colgroup>
        <thead><tr>
          <th></th><th>group</th>
          <th title="how many segments are in it">size</th>
          <th title="the centre's speed">centre x</th>
          <th title="the centre's junction density">centre y</th>
          <th title="squared distances from its own members, summed">spread</th>
        </tr></thead>
        <tbody>${rows}</tbody>
        <tfoot><tr><td colspan="6">
          Inertia is those spreads added up: <b>${fmt(frame.inertia, 1)}</b>.
          The groups have no names and no meaning &mdash; reading one as
          &ldquo;the fast roads&rdquo; is your doing, not the
          algorithm's.
        </td></tr></tfoot>
      </table>`;
  }

  function drawElbow(host, seedKey, k) {
    const vals = elbow(seedKey);
    const top = Math.max(...Object.values(vals));
    const rows = [2, 3, 4, 5].map((kk) => `
      <div class="mw-barrow">
        <span>k = ${kk}${kk === k ? " &larr; now" : ""}</span>
        <span class="mw-meter ${kk === k ? "accent" : ""}"><span
          style="width:${(vals[kk] / top) * 100}%"></span></span>
        <span class="v">${fmt(vals[kk], 1)}</span>
      </div>`).join("");
    host.innerHTML = `<div class="mw-bars">${rows}</div>
      <p class="mw-sub">It falls at every k, and it always will &mdash; at
      k = 36 every segment is its own group and the inertia is zero. So the
      number to choose is the bend, not the bottom.</p>`;
  }

  function drawStats(host, frame, run) {
    const at = frame.kind === "init" ? "&mdash;" : fmt(frame.inertia, 1);
    host.innerHTML = `
      <div class="mw-stat accent"><b>${at}</b>inertia right now</div>
      <div class="mw-stat"><b>${fmt(run.inertia, 1)}</b>
        where this run ends up</div>
      <div class="mw-stat"><b>${run.its}</b>
        iteration${run.its === 1 ? "" : "s"} to settle</div>`;
  }

  /* --------------------------------------------------------- the narration */

  function story(frame, run) {
    if (frame.kind === "init") {
      return `<b>${run.k} centres, placed before anything is known.</b>
        This start is ${escape(SEEDS[run.seedKey].blurb)}. Nothing has been
        assigned, no distance has been measured, and the inertia is not
        defined yet. Step forward.`;
    }
    if (frame.kind === "assign") {
      if (frame.changed === 0) {
        return `<b>Nobody moved.</b> A whole assign step and not one of the
          36 segments changed group, so the centres would land in exactly
          the same places again. That is the stopping rule &mdash; and the
          inertia, ${fmt(frame.inertia, 1)}, is as low as this start can get
          it. A different start can still do better or worse.`;
      }
      if (frame.changed === null) {
        return `<b>First assignment.</b> Every segment went to its nearest
          centre, and the inertia is now defined: ${fmt(frame.inertia, 1)}.
          Notice the centres have not moved a millimetre &mdash; this step
          only ever changes colours.`;
      }
      return `<b>${frame.changed} segment${frame.changed === 1 ? "" : "s"}
        changed group</b> (circled), because the centres moved last step
        and some segments are now nearer a different one. Inertia:
        ${fmt(frame.inertia, 1)}. The centres themselves are untouched.`;
    }
    return `<b>The centres moved to the middle of their members.</b>
      ${frame.movedCount} of ${frame.cent.length} shifted; the dashed rings
      are where they were. No segment was reassigned, yet the inertia still
      fell to ${fmt(frame.inertia, 1)} &mdash; the same groups, measured
      from better centres.`;
  }

  /* ----------------------------------------------------------------- wiring */

  const svg = document.getElementById("km-chart");
  const keyHost = document.getElementById("km-key");
  const statsHost = document.getElementById("km-stats");
  const eqHead = document.getElementById("km-eq-head");
  const eqBody = document.getElementById("km-eq");
  const tableHost = document.getElementById("km-table");
  const elbowHost = document.getElementById("km-elbow");
  const storyHost = document.getElementById("km-story");

  const kPick = document.getElementById("km-k");
  const seedPick = document.getElementById("km-seed");
  const linesPick = document.getElementById("km-lines");

  let run = buildFrames(Number(kPick.value), seedPick.value);

  const label = (frame) => (frame.kind === "init"
    ? "the starting centres"
    : `iteration ${frame.it}, ${frame.kind}`);

  const stepper = W.createStepper({
    root,
    els: W.controls("km"),
    frames: run.frames,
    playMs: 1100,
    group: (frame) => (frame.kind === "init" ? "start" : `it ${frame.it}`),
    marked: (frame) => (frame.kind === "assign"
      ? frame.changed === null || frame.changed > 0
      : frame.movedCount > 0),
    tickLabel: (frame) => label(frame),
    countText: (frame, i, all) =>
      `<b>${label(frame)}</b> &middot; step ${i} of ${all.length - 1}`,
    render(frame) {
      drawFigure(svg, frame, linesPick.checked);
      drawKey(keyHost, frame, run.k);
      drawStats(statsHost, frame, run);
      drawEquation(eqHead, eqBody, frame, run.k);
      drawTable(tableHost, frame);
      drawElbow(elbowHost, run.seedKey, run.k);
      storyHost.innerHTML = story(frame, run);
    },
  });

  function restart() {
    run = buildFrames(Number(kPick.value), seedPick.value);
    stepper.rebuild(run.frames, 0);
  }

  kPick.addEventListener("change", restart);
  seedPick.addEventListener("change", restart);
  linesPick.addEventListener("change", () => stepper.repaint());
})();
