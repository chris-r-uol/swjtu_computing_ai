/* A decision tree, grown one split at a time, with the measurement that
   chose each split shown next to it.

   The tree is grown breadth-first rather than depth-first. Greedy
   construction is normally depth-first, and the final tree is identical
   either way, but breadth-first means each step of the widget adds a node
   at the shallowest place available — so the tree fills out a level at a
   time and the depth-against-accuracy story is readable as you step.

   SWJTU x ITS Leeds — Computing with AI
*/

(function decisionTree() {
  "use strict";

  const W = window.ModelWidget;
  const root = document.getElementById("dt");
  if (!root || !W) return;

  const { fmt, pct, eqRow, eqTable } = W;

  /* ------------------------------------------------------------- the data */

  /* The same 24 collisions as the logistic page, plus the vehicle count
     that page ignores. HELD is kept back entirely: the tree is never
     allowed to look at it, and it is the only thing on the page that can
     tell you when to stop. */
  const TRAIN = [
    [20, 2, 0], [20, 1, 0], [20, 3, 0], [20, 2, 0],
    [30, 2, 0], [30, 3, 0], [30, 1, 1], [30, 2, 0], [30, 4, 0], [30, 2, 0],
    [40, 2, 0], [40, 1, 1], [40, 3, 0], [40, 2, 0],
    [50, 2, 1], [50, 1, 1], [50, 3, 0], [50, 2, 0],
    [60, 1, 1], [60, 2, 1], [60, 2, 0], [60, 3, 1],
    [70, 2, 1], [70, 1, 1],
  ];
  const HELD = [
    [20, 2, 0], [30, 2, 0], [30, 1, 0], [40, 2, 0], [40, 1, 1], [50, 2, 0],
    [50, 1, 1], [60, 2, 1], [60, 3, 0], [70, 2, 1], [70, 1, 1], [30, 3, 0],
  ];

  const FEATURES = [
    { key: 0, name: "speed limit", short: "mph", unit: " mph" },
    { key: 1, name: "vehicles", short: "veh", unit: "" },
  ];

  const MAX_DEPTH = 6;

  /* ------------------------------------------------------------- the maths */

  function gini(rows) {
    if (!rows.length) return 0;
    const p = rows.reduce((a, r) => a + r[2], 0) / rows.length;
    return 1 - p * p - (1 - p) * (1 - p);
  }
  const seriousIn = (rows) => rows.reduce((a, r) => a + r[2], 0);
  const majority = (rows) => (seriousIn(rows) * 2 >= rows.length ? 1 : 0);

  /* Every cut-off the tree would actually try: the midpoint between each
     pair of neighbouring values that appear in this group. */
  function candidatesFor(rows) {
    const out = [];
    for (const f of FEATURES) {
      const vals = [...new Set(rows.map((r) => r[f.key]))].sort((a, b) => a - b);
      for (let i = 0; i < vals.length - 1; i += 1) {
        const thr = (vals[i] + vals[i + 1]) / 2;
        const L = rows.filter((r) => r[f.key] <= thr);
        const R = rows.filter((r) => r[f.key] > thr);
        if (!L.length || !R.length) continue;
        const weighted = (L.length * gini(L) + R.length * gini(R)) / rows.length;
        out.push({ f, thr, L, R, weighted, gain: gini(rows) - weighted });
      }
    }
    out.sort((a, b) => b.gain - a.gain);
    return out;
  }

  /* --------------------------------------------------------- growing it */

  function grow(minSplit) {
    const start = {
      rows: TRAIN, depth: 0, path: "", pred: majority(TRAIN),
      gini: gini(TRAIN), split: null, kids: null,
      box: { x0: 15, x1: 75, y0: 0.5, y1: 4.5 },
    };

    const predict = (r) => {
      let n = start;
      while (n.kids) {
        n = r[n.split.f.key] <= n.split.thr ? n.kids[0] : n.kids[1];
      }
      return n.pred;
    };
    const accOn = (data) =>
      data.filter((r) => predict(r) === r[2]).length / data.length;

    const leavesOf = () => {
      const out = [];
      (function walk(n) {
        if (!n.kids) out.push(n);
        else { walk(n.kids[0]); walk(n.kids[1]); }
      })(start);
      return out;
    };
    const depthOf = () => Math.max(...leavesOf().map((n) => n.depth));

    /* Each frame records a snapshot, so stepping back is a lookup rather
       than an unpick. The nodes themselves are shared and mutate as the
       tree grows, so a frame stores the set of splits that exist at that
       point and the renderer honours it. */
    const frames = [];
    const snapshot = (node, cand) => {
      const live = new Set();
      (function walk(n) {
        if (!n.kids) return;
        live.add(n.path);
        walk(n.kids[0]); walk(n.kids[1]);
      })(start);
      frames.push({
        splitAt: node ? node.path : null,
        node, cand,
        live,
        train: accOn(TRAIN), held: accOn(HELD),
        leaves: leavesOf().length, depth: depthOf(),
        leafList: leavesOf().map((n) => ({
          path: n.path, rows: n.rows, pred: n.pred, gini: n.gini,
          depth: n.depth, box: n.box,
        })),
      });
    };

    snapshot(null, null);

    const queue = [start];
    while (queue.length) {
      const n = queue.shift();
      if (n.depth >= MAX_DEPTH || n.rows.length < minSplit || n.gini === 0) {
        continue;
      }
      const cands = candidatesFor(n.rows);
      if (!cands.length || cands[0].gain <= 1e-12) continue;
      const best = cands[0];
      n.split = best;

      const cut = (side) => {
        const box = { ...n.box };
        if (best.f.key === 0) {
          if (side === "L") box.x1 = Math.min(box.x1, best.thr);
          else box.x0 = Math.max(box.x0, best.thr);
        } else if (side === "L") box.y1 = Math.min(box.y1, best.thr);
        else box.y0 = Math.max(box.y0, best.thr);
        return box;
      };

      n.kids = ["L", "R"].map((side, i) => {
        const rows = i === 0 ? best.L : best.R;
        return {
          rows, depth: n.depth + 1, path: n.path + side,
          pred: majority(rows), gini: gini(rows), split: null, kids: null,
          box: cut(side),
        };
      });
      queue.push(n.kids[0], n.kids[1]);
      snapshot(n, cands);
    }

    const bestHeld = Math.max(...frames.map((f) => f.held));
    frames.forEach((f) => { f.isBest = f.held === bestHeld; });
    return frames;
  }

  /* --------------------------------------------------------------- figure */

  const plot = W.createPlot({
    w: 560, h: 420, left: 62, right: 544, top: 22, bottom: 344,
    xDomain: [15, 75], yDomain: [0.5, 4.5],
  });
  const XT = [20, 30, 40, 50, 60, 70];
  const YT = [1, 2, 3, 4];

  /* Records share exactly the same pair of values all the time, so spread
     each identical group over a small patch instead of stacking them. */
  function spread(data) {
    const groups = {};
    data.forEach((r, i) => {
      const key = `${r[0]}-${r[1]}`;
      (groups[key] = groups[key] || []).push(i);
    });
    const at = new Array(data.length);
    Object.values(groups).forEach((idx) => {
      idx.forEach((i, k) => {
        const ring = idx.length;
        const angle = (2 * Math.PI * k) / Math.max(1, ring);
        const rad = ring === 1 ? 0 : 0.22;
        at[i] = [data[i][0] + Math.cos(angle) * rad * 14,
                 data[i][1] + Math.sin(angle) * rad];
      });
    });
    return at;
  }
  const TJ = spread(TRAIN);
  const HJ = spread(HELD);

  function predictWith(frame, r) {
    for (const leaf of frame.leafList) {
      const b = leaf.box;
      if (r[0] > b.x0 && r[0] <= b.x1 && r[1] > b.y0 && r[1] <= b.y1) {
        return leaf.pred;
      }
    }
    return frame.leafList[0].pred;
  }

  function drawFigure(svg, frame, showHeld) {
    const bits = [];
    bits.push(`<title id="dt-chart-title">Speed limit against vehicles
      involved, carved into ${frame.leaves} rectangles by the tree so
      far.</title>`);
    bits.push(plot.defs());

    const inner = [];

    for (const leaf of frame.leafList) {
      const b = leaf.box;
      const x = plot.sx(Math.max(plot.x0, b.x0));
      const y = plot.sy(Math.min(plot.y1, b.y1));
      const wdt = plot.sx(Math.min(plot.x1, b.x1)) - x;
      const hgt = plot.sy(Math.max(plot.y0, b.y0)) - y;
      inner.push(`<rect x="${x}" y="${y}" width="${wdt}" height="${hgt}"
        fill="${leaf.pred ? "var(--accent)" : "var(--brand)"}"
        opacity="${leaf.gini === 0 ? 0.16 : 0.09}"
        stroke="var(--page)" stroke-width="2"></rect>`);
      if (wdt > 48 && hgt > 22) {
        inner.push(`<text x="${x + 6}" y="${y + 14}" font-size="10.5"
          font-weight="700" text-anchor="start"
          fill="${leaf.pred ? "var(--accent)" : "var(--brand)"}"
          stroke="var(--page)" stroke-width="3" paint-order="stroke"
          >${leaf.pred ? "serious" : "slight"}</text>`);
      }
    }

    inner.push(plot.grid(XT, YT));

    // The split made at this step, drawn heavier than the rest.
    if (frame.node && frame.node.split) {
      const s = frame.node.split;
      const b = frame.node.box;
      const seg = s.f.key === 0
        ? [[plot.sx(s.thr), plot.sy(Math.min(b.y1, plot.y1))],
           [plot.sx(s.thr), plot.sy(Math.max(b.y0, plot.y0))]]
        : [[plot.sx(Math.max(b.x0, plot.x0)), plot.sy(s.thr)],
           [plot.sx(Math.min(b.x1, plot.x1)), plot.sy(s.thr)]];
      inner.push(`<line x1="${seg[0][0]}" y1="${seg[0][1]}" x2="${seg[1][0]}"
        y2="${seg[1][1]}" stroke="var(--page)" stroke-width="6"></line>`);
      inner.push(`<line x1="${seg[0][0]}" y1="${seg[0][1]}" x2="${seg[1][0]}"
        y2="${seg[1][1]}" stroke="var(--ink)" stroke-width="3"></line>`);
    }

    bits.push(plot.clipped(inner.join("")));

    bits.push(plot.axes({
      xTicks: XT, yTicks: YT,
      xLabel: "speed limit of the road (mph)",
      yLabel: "vehicles involved",
      yTitleX: 20,
    }));

    TRAIN.forEach((r, i) => {
      const cx = plot.sx(TJ[i][0]);
      const cy = plot.sy(TJ[i][1]);
      if (predictWith(frame, r) !== r[2]) {
        bits.push(`<circle cx="${cx}" cy="${cy}" r="8.5" fill="none"
          stroke="var(--warn)" stroke-width="2.2"></circle>`);
      }
      bits.push(r[2]
        ? `<circle cx="${cx}" cy="${cy}" r="5" fill="var(--accent)"
           stroke="var(--page)" stroke-width="1.3"></circle>`
        : `<rect x="${cx - 4.4}" y="${cy - 4.4}" width="8.8" height="8.8"
           rx="1.3" fill="var(--brand)" stroke="var(--page)"
           stroke-width="1.3"></rect>`);
    });

    if (showHeld) {
      HELD.forEach((r, i) => {
        const cx = plot.sx(HJ[i][0]);
        const cy = plot.sy(HJ[i][1]);
        const colour = r[2] ? "var(--accent)" : "var(--brand)";
        if (predictWith(frame, r) !== r[2]) {
          bits.push(`<circle cx="${cx}" cy="${cy}" r="8.5" fill="none"
            stroke="var(--warn)" stroke-width="2.2"
            stroke-dasharray="3 2"></circle>`);
        }
        bits.push(`<path d="M ${cx} ${cy - 5.4} L ${cx + 5.4} ${cy}
          L ${cx} ${cy + 5.4} L ${cx - 5.4} ${cy} Z" fill="var(--page)"
          stroke="${colour}" stroke-width="2"></path>`);
      });
    }

    svg.innerHTML = bits.join("");
  }

  function drawKey(host, showHeld) {
    const dot = (inner) =>
      `<svg width="16" height="16" viewBox="0 0 16 16">${inner}</svg>`;
    const parts = [
      `<span>${dot(`<circle cx="8" cy="8" r="5"
        fill="var(--accent)"></circle>`)} serious (training)</span>`,
      `<span>${dot(`<rect x="3.5" y="3.5" width="9" height="9" rx="1.3"
        fill="var(--brand)"></rect>`)} slight (training)</span>`,
    ];
    if (showHeld) {
      parts.push(`<span>${dot(`<path d="M 8 2.5 L 13.5 8 L 8 13.5 L 2.5 8 Z"
        fill="var(--page)" stroke="var(--ink-faint)"
        stroke-width="2"></path>`)} held out, never seen</span>`);
    }
    parts.push(`<span>${dot(`<circle cx="8" cy="8" r="6" fill="none"
      stroke="var(--warn)" stroke-width="2.2"></circle>`)}
      the tree gets this one wrong</span>`);
    host.innerHTML = parts.join("");
  }

  /* ---------------------------------------------------------- the tree */

  function drawTree(svg, frame) {
    /* Lay the leaves out left to right, then put every parent above the
       middle of its children. */
    const nodes = [];
    let nextX = 0;
    (function walk(leafOrNode) {
      const n = leafOrNode;
      if (!n.kids || !frame.live.has(n.path)) {
        n._x = nextX; nextX += 1; nodes.push(n); return n._x;
      }
      const a = walk(n.kids[0]);
      const b = walk(n.kids[1]);
      n._x = (a + b) / 2; nodes.push(n);
      return n._x;
    })(frame.rootNode);

    const cols = Math.max(1, nextX);
    const colW = 96;
    const rowH = 62;
    const width = Math.max(520, cols * colW);
    const height = (frame.depth + 1) * rowH + 26;
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const px = (n) => (n._x + 0.5) * (width / cols);
    const py = (n) => n.depth * rowH + 24;

    const bits = [`<title id="dt-tree-title">The tree as it stands, with
      ${frame.leaves} leaves.</title>`];

    for (const n of nodes) {
      if (!n.kids || !frame.live.has(n.path)) continue;
      for (const kid of n.kids) {
        bits.push(`<line x1="${px(n)}" y1="${py(n) + 11}" x2="${px(kid)}"
          y2="${py(kid) - 13}" stroke="var(--panel-edge)"
          stroke-width="1.6"></line>`);
      }
      const s = n.split;
      bits.push(`<text x="${(px(n) + px(n.kids[0])) / 2 - 8}"
        y="${py(n) + 30}" font-size="9" text-anchor="end"
        fill="var(--ink-faint)">yes</text>`);
      bits.push(`<text x="${(px(n) + px(n.kids[1])) / 2 + 8}"
        y="${py(n) + 30}" font-size="9" text-anchor="start"
        fill="var(--ink-faint)">no</text>`);
      const here = n.path === frame.splitAt;
      bits.push(`<rect x="${px(n) - 46}" y="${py(n) - 13}" width="92"
        height="26" rx="5" fill="var(--page)"
        stroke="${here ? "var(--ink)" : "var(--panel-edge)"}"
        stroke-width="${here ? 2.2 : 1.4}"></rect>`);
      bits.push(`<text x="${px(n)}" y="${py(n) + 4}" font-size="11"
        font-weight="600" text-anchor="middle" fill="var(--ink)"
        >${s.f.short} &le; ${fmt(s.thr, s.f.key === 0 ? 0 : 1)}</text>`);
    }

    for (const n of nodes) {
      if (n.kids && frame.live.has(n.path)) continue;
      const ser = seriousIn(n.rows);
      const colour = n.pred ? "var(--accent)" : "var(--brand)";
      bits.push(`<rect x="${px(n) - 42}" y="${py(n) - 13}" width="84"
        height="30" rx="5" fill="${colour}" fill-opacity="0.12"
        stroke="${colour}" stroke-width="1.6"></rect>`);
      bits.push(`<text x="${px(n)}" y="${py(n) + 1}" font-size="10.5"
        font-weight="700" text-anchor="middle" fill="${colour}"
        >${n.pred ? "serious" : "slight"}</text>`);
      bits.push(`<text x="${px(n)}" y="${py(n) + 12}" font-size="9"
        text-anchor="middle" fill="var(--ink-faint)"
        >${ser}/${n.rows.length}${n.gini === 0 ? " pure" : ""}</text>`);
    }

    svg.innerHTML = bits.join("");
  }

  /* ------------------------------------------------------- the arithmetic */

  function drawEquation(head, body, frame) {
    if (!frame.node) {
      head.textContent = "Before any split";
      body.innerHTML = eqTable([
        eqRow([["records", "lhs"], ["=", "op"], String(TRAIN.length)]),
        eqRow([["serious", "lhs"], ["=", "op"], String(seriousIn(TRAIN))]),
        eqRow([["gini", "lhs"], ["=", "op"], fmt(gini(TRAIN), 3)]),
      ]) + `<p class="mw-sub">
          One leaf holding everything. It predicts <b>slight</b>, because
          most of them are, and gets ${pct(1 - seriousIn(TRAIN) / TRAIN.length, 1)}
          of the training records right by doing nothing at all. That is the
          number every later step has to beat.
        </p>`;
      return;
    }

    const n = frame.node;
    const s = n.split;
    const best = frame.cand[0];
    const runnerUp = frame.cand[1];

    head.innerHTML = `Splitting ${n.path ? `the <code>${n.path}</code> group`
      : "the root"} &mdash; ${n.rows.length} records`;

    const giniRow = (name, rows, cls) => eqRow([
      [name, "lhs"], ["=", "op"],
      `${rows.length} records, ${seriousIn(rows)} serious`, ["&rarr;", "op"],
      [`gini ${fmt(gini(rows), 3)}`, cls || ""],
    ]);

    const sums = eqTable([
      giniRow("before", n.rows),
      giniRow(`${s.f.short} &le; ${fmt(s.thr, s.f.key === 0 ? 0 : 1)}`, s.L),
      giniRow(`${s.f.short} &gt; ${fmt(s.thr, s.f.key === 0 ? 0 : 1)}`, s.R),
      eqRow([["weighted", "lhs"], ["=", "op"],
             `(${s.L.length}&times;${fmt(gini(s.L), 3)} + ${s.R.length}&times;${
               fmt(gini(s.R), 3)}) / ${n.rows.length}`,
             ["=", "op"], [fmt(s.weighted, 3), "out"]]),
      eqRow([["gain", "lhs"], ["=", "op"],
             `${fmt(gini(n.rows), 3)} &minus; ${fmt(s.weighted, 3)}`,
             ["=", "op"], [fmt(s.gain, 3), "good"]]),
    ]);

    const bars = frame.cand.map((c) => {
      const chosen = c === best;
      const width = best.gain > 0 ? (c.gain / best.gain) * 100 : 0;
      return `<div class="mw-barrow">
        <span>${c.f.short} &le; ${fmt(c.thr, c.f.key === 0 ? 0 : 1)}</span>
        <span class="mw-meter${chosen ? " good" : " accent"}">
          <span style="width:${Math.max(0, width)}%"></span></span>
        <span class="v">${fmt(c.gain, 3)}</span>
      </div>`;
    }).join("");

    const close = runnerUp && best.gain - runnerUp.gain < 0.02
      ? `<p class="mw-sub"><b>That was close.</b> The runner-up,
         <code>${runnerUp.f.short} &le; ${fmt(runnerUp.thr,
           runnerUp.f.key === 0 ? 0 : 1)}</code>, scored
         ${fmt(runnerUp.gain, 3)} against ${fmt(best.gain, 3)}. A couple of
         different records and the tree below this point would look
         nothing like it does.</p>`
      : "";

    body.innerHTML = sums
      + `<hr class="mw-rule">
         <h4 class="mw-head">Every split it considered here</h4>
         <div class="mw-bars">${bars}</div>${close}`;
  }

  /* --------------------------------------------------------- leaf table */

  function ruleOf(leaf) {
    const b = leaf.box;
    const parts = [];
    if (b.x0 > 15) parts.push(`mph &gt; ${fmt(b.x0, 0)}`);
    if (b.x1 < 75) parts.push(`mph &le; ${fmt(b.x1, 0)}`);
    if (b.y0 > 0.5) parts.push(`veh &gt; ${fmt(b.y0, 1)}`);
    if (b.y1 < 4.5) parts.push(`veh &le; ${fmt(b.y1, 1)}`);
    return parts.length ? parts.join(", ") : "everything";
  }

  function drawLeaves(host, frame) {
    const rows = frame.leafList.map((leaf, i) => {
      const ser = seriousIn(leaf.rows);
      const pure = leaf.gini === 0;
      return `<tr>
        <td class="idx">${i + 1}</td>
        <td title="${ruleOf(leaf).replace(/&[a-z]+;/g, " ")}"
          >${ruleOf(leaf)}</td>
        <td class="n">${leaf.rows.length}</td>
        <td class="n">${ser}</td>
        <td>${leaf.pred ? "serious" : "slight"}</td>
        <td class="n">${fmt(leaf.gini, 3)}</td>
        <td class="mark ${pure ? "right" : "wrong"}">${
          pure ? "&#10003;" : "&#8226;"}</td>
      </tr>`;
    }).join("");

    host.innerHTML = `
      <table class="mw-data">
        <colgroup>
          <col style="width:6%"><col style="width:45%"><col style="width:8%">
          <col style="width:8%"><col style="width:16%"><col style="width:11%">
          <col style="width:6%">
        </colgroup>
        <thead><tr>
          <th></th><th>the rule to get here</th>
          <th title="records in this leaf">n</th>
          <th title="how many of them were serious">ser</th>
          <th>predicts</th><th>gini</th><th title="pure?"></th>
        </tr></thead>
        <tbody>${rows}</tbody>
        <tfoot><tr><td colspan="7">
          A tick means the leaf holds only one class. A leaf with a gini
          above zero still gives a confident answer, and is wrong some of
          the time by construction.
        </td></tr></tfoot>
      </table>`;
  }

  function drawStats(host, frame, frames) {
    const bestHeld = Math.max(...frames.map((f) => f.held));
    host.innerHTML = `
      <div class="mw-stat"><b>${pct(frame.train, 1)}</b>
        on the 24 it trained on</div>
      <div class="mw-stat ${frame.held === bestHeld ? "good" : "warn"}">
        <b>${pct(frame.held, 1)}</b>on the 12 held back</div>
      <div class="mw-stat"><b>${frame.leaves}</b>leaves</div>
      <div class="mw-stat"><b>${frame.depth}</b>deepest question</div>`;
  }

  /* --------------------------------------------------------- the narration */

  function story(frame, index, frames) {
    if (!frame.node) {
      return `No questions yet. The tree is one leaf that says
        <b>slight</b> to everything, which is right
        ${pct(frame.train, 1)} of the time on the training records and
        ${pct(frame.held, 1)} of the time on the held-out ones. Press
        <b>Split</b>.`;
    }

    const s = frame.node.split;
    const prev = frames[index - 1];
    const bestHeld = Math.max(...frames.map((f) => f.held));
    const dHeld = frame.held - prev.held;
    const dTrain = frame.train - prev.train;

    let text = `It asked every question it could about these
      ${frame.node.rows.length} records and took <b>${s.f.name}
      &le; ${fmt(s.thr, s.f.key === 0 ? 0 : 1)}</b>, the one that left the
      two halves least mixed. `;

    if (dTrain > 0 && dHeld > 0) {
      text += `Both scores went up. That is a split doing its job.`;
    } else if (dTrain > 0 && dHeld === 0) {
      text += `The training score went up and the held-out score did not
        move. The tree has learned something about these 24 records that
        does not appear to be true of anything else.`;
    } else if (dHeld < 0) {
      text += `<b>The training score ${dTrain > 0 ? "went up" : "did not move"}
        and the held-out score fell, from ${pct(prev.held, 1)} to
        ${pct(frame.held, 1)}.</b> This split made the tree bigger and the
        model worse, and nothing in the Gini calculation could have warned
        you.`;
    } else {
      text += `Neither score moved. The tree is now carving up groups too
        small to tell it anything.`;
    }

    if (frame.held === bestHeld && dHeld > 0) {
      text += ` <b>This is the best it gets: ${pct(frame.held, 1)} held
        out.</b> Keep going and watch what happens.`;
    }
    if (index === frames.length - 1) {
      text += ` Nothing left to split. Final tree: ${frame.leaves} leaves,
        ${pct(frame.train, 1)} on what it saw and ${pct(frame.held, 1)} on
        what it did not.`;
    }
    return text;
  }

  /* ----------------------------------------------------------------- wiring */

  const svg = document.getElementById("dt-chart");
  const treeSvg = document.getElementById("dt-tree");
  const keyHost = document.getElementById("dt-key");
  const statsHost = document.getElementById("dt-stats");
  const eqHead = document.getElementById("dt-eq-head");
  const eqBody = document.getElementById("dt-eq");
  const leafHost = document.getElementById("dt-leaves");
  const storyHost = document.getElementById("dt-story");
  const minsPick = document.getElementById("dt-mins");
  const holdPick = document.getElementById("dt-hold");

  let frames = [];

  function build() {
    frames = grow(Number(minsPick.value));
    // Every frame draws the same tree object, filtered by its own live set.
    const rootNode = frames[frames.length - 1].node
      ? findRoot(frames) : null;
    frames.forEach((f) => { f.rootNode = rootNode; });
    return frames;
  }

  /* The root is the node every frame's tree hangs from. grow() keeps the
     nodes, so recover it from the first split. */
  function findRoot(list) {
    const first = list.find((f) => f.node && f.node.path === "");
    return first ? first.node : null;
  }

  build();

  const stepper = W.createStepper({
    root,
    els: W.controls("dt"),
    frames,
    group: (frame) => (frame.node ? `d${frame.node.depth + 1}` : "start"),
    marked: (frame, i) => i > 0 && frame.held < frames[i - 1].held,
    tickLabel: (frame, i) => (frame.node
      ? `Step ${i}: split on ${frame.node.split.f.name}, held-out ${
        pct(frame.held, 1)}`
      : "Before any split"),
    countText: (frame, i, all) => `split <b>${i}</b> of ${all.length - 1}
      &middot; <b>${frame.leaves}</b> leaves`,
    render(frame, i) {
      drawFigure(svg, frame, holdPick.checked);
      drawTree(treeSvg, frame);
      drawKey(keyHost, holdPick.checked);
      drawStats(statsHost, frame, frames);
      drawEquation(eqHead, eqBody, frame);
      drawLeaves(leafHost, frame);
      storyHost.innerHTML = story(frame, i, frames);
    },
  });

  minsPick.addEventListener("change", () => {
    stepper.rebuild(build(), 0);
  });
  holdPick.addEventListener("change", () => stepper.repaint());
})();
