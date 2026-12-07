/* Shared parts of the model widgets in docs/pages/.

   The widgets all work the same way, and they work that way on purpose:

     The whole run is computed into an array of frames BEFORE anything is
     drawn. Pressing Step does not advance an algorithm; it advances an
     index. That is what makes stepping backwards exact rather than a
     re-simulation, and it is why the strip of ticks can show you where the
     interesting steps are before you get to them.

   So each page supplies two things: a function that builds the frames, and
   a function that draws one. Everything in this file is the machinery in
   between — the buttons, the strip, the keyboard, the number formatting and
   the plot axes.

   SWJTU x ITS Leeds — Computing with AI
*/

window.ModelWidget = (function kit() {
  "use strict";

  /* ------------------------------------------------------------- numbers */

  /* Floating point noise must never decide a classification. Rounding to
     six places before comparing with zero keeps 1e-17 from becoming an
     answer. */
  const tidy = (v) => Math.round(v * 1e6) / 1e6;

  function fmt(v, dp) {
    const places = dp === undefined ? 2 : dp;
    const n = Math.abs(v) < 5e-7 ? 0 : v;
    const s = n.toFixed(places);
    return /^-0\.?0*$/.test(s) ? (0).toFixed(places) : s;
  }

  /* Negative numbers get brackets, so "a + -3.60" never appears. */
  const paren = (v, dp) => (v < 0 ? `(${fmt(v, dp)})` : fmt(v, dp));

  const pct = (v, dp) => `${(v * 100).toFixed(dp === undefined ? 0 : dp)}%`;

  const signed = (v) => (v > 0 ? "+1" : "-1");

  function escape(text) {
    return String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* ---------------------------------------------------- equation tables */

  /* cells is a list of [html, className]. The className "lhs" left-aligns,
     "op" centres an operator, "out" bolds a result. */
  function eqRow(cells, cls) {
    return `<tr${cls ? ` class="${cls}"` : ""}>${
      cells.map((cell) => {
        const text = Array.isArray(cell) ? cell[0] : cell;
        const c = Array.isArray(cell) ? cell[1] : "";
        return `<td${c ? ` class="${c}"` : ""}>${text}</td>`;
      }).join("")}</tr>`;
  }

  function eqTable(rows, cls) {
    return `<div class="mw-scroll"><table class="mw-eq${cls ? ` ${cls}` : ""}">`
      + `<tbody>${rows.join("")}</tbody></table></div>`;
  }

  /* --------------------------------------------------- geometry, in data
     coordinates, so every page can think in speeds and junctions rather
     than pixels. A half-plane is written a*x + b*y + c >= 0. */

  function rectPoly(x0, y0, x1, y1) {
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  }

  /* Sutherland-Hodgman: keep the part of a convex polygon on the >= 0 side.
     Used to carve a plot rectangle into the regions a model decides
     differently, exactly, rather than by colouring in a grid of squares. */
  function clipHalf(poly, a, b, c) {
    const side = (p) => a * p[0] + b * p[1] + c;
    const out = [];
    for (let i = 0; i < poly.length; i += 1) {
      const cur = poly[i];
      const nxt = poly[(i + 1) % poly.length];
      const dCur = side(cur);
      const dNxt = side(nxt);
      if (dCur >= 0) out.push(cur);
      if ((dCur >= 0) !== (dNxt >= 0)) {
        const t = dCur / (dCur - dNxt);
        out.push([cur[0] + t * (nxt[0] - cur[0]),
                  cur[1] + t * (nxt[1] - cur[1])]);
      }
    }
    return out;
  }

  /* The segment of the line a*x + b*y + c = 0 that crosses a rectangle,
     or null when the line misses it entirely. */
  function lineInRect(x0, y0, x1, y1, a, b, c) {
    const norm = Math.hypot(a, b);
    if (norm < 1e-9) return null;
    const cx = (x0 + x1) / 2;
    const cy = (y0 + y1) / 2;
    const t = (a * cx + b * cy + c) / (norm * norm);
    const p = [cx - t * a, cy - t * b];
    const dir = [-b / norm, a / norm];
    const BIG = 1e4;
    let seg = [
      [p[0] - BIG * dir[0], p[1] - BIG * dir[1]],
      [p[0] + BIG * dir[0], p[1] + BIG * dir[1]],
    ];
    // Clip the long segment to each edge in turn.
    const edges = [[1, 0, -x0], [-1, 0, x1], [0, 1, -y0], [0, -1, y1]];
    for (const [ea, eb, ec] of edges) {
      const d0 = ea * seg[0][0] + eb * seg[0][1] + ec;
      const d1 = ea * seg[1][0] + eb * seg[1][1] + ec;
      if (d0 < 0 && d1 < 0) return null;
      if (d0 < 0 || d1 < 0) {
        const t2 = d0 / (d0 - d1);
        const cut = [seg[0][0] + t2 * (seg[1][0] - seg[0][0]),
                     seg[0][1] + t2 * (seg[1][1] - seg[0][1])];
        seg = d0 < 0 ? [cut, seg[1]] : [seg[0], cut];
      }
    }
    return { x1: seg[0][0], y1: seg[0][1], x2: seg[1][0], y2: seg[1][1] };
  }

  /* ------------------------------------------------------------- plotting */

  let clipSeq = 0;

  function createPlot(opts) {
    const p = {
      w: opts.w || 560,
      h: opts.h || 448,
      L: opts.left === undefined ? 62 : opts.left,
      R: opts.right === undefined ? 544 : opts.right,
      T: opts.top === undefined ? 22 : opts.top,
      B: opts.bottom === undefined ? 372 : opts.bottom,
      x0: opts.xDomain[0], x1: opts.xDomain[1],
      y0: opts.yDomain[0], y1: opts.yDomain[1],
      id: `mw-clip-${(clipSeq += 1)}`,
    };

    p.sx = (v) => p.L + ((v - p.x0) / (p.x1 - p.x0)) * (p.R - p.L);
    p.sy = (v) => p.B - ((v - p.y0) / (p.y1 - p.y0)) * (p.B - p.T);
    p.rect = () => rectPoly(p.x0, p.y0, p.x1, p.y1);
    p.points = (poly) =>
      poly.map((q) => `${p.sx(q[0])},${p.sy(q[1])}`).join(" ");

    p.defs = () => `<defs><clipPath id="${p.id}"><rect x="${p.L}" y="${p.T}"
      width="${p.R - p.L}" height="${p.B - p.T}"></rect></clipPath></defs>`;

    p.clipped = (inner) => `<g clip-path="url(#${p.id})">${inner}</g>`;

    /* Faint gridlines at every tick, stronger at the labelled ones. */
    p.grid = (xs, ys) => [
      ...xs.map((v, i) => `<line x1="${p.sx(v)}" y1="${p.T}" x2="${p.sx(v)}"
        y2="${p.B}" stroke="var(--rule)" stroke-width="${i % 2 ? 0.6 : 1}"
        opacity="${i % 2 ? 0.5 : 0.85}"></line>`),
      ...ys.map((v, i) => `<line x1="${p.L}" y1="${p.sy(v)}" x2="${p.R}"
        y2="${p.sy(v)}" stroke="var(--rule)" stroke-width="${i % 2 ? 0.6 : 1}"
        opacity="${i % 2 ? 0.5 : 0.85}"></line>`),
    ].join("");

    /* Axis lines, ticks, tick labels, an optional second line of tick
       labels in real-world units, and the two axis titles. */
    p.axes = (o) => {
      const bits = [];
      bits.push(`<line x1="${p.L}" y1="${p.B}" x2="${p.R}" y2="${p.B}"
        stroke="var(--ink-faint)" stroke-width="1.2"></line>`);
      bits.push(`<line x1="${p.L}" y1="${p.T}" x2="${p.L}" y2="${p.B}"
        stroke="var(--ink-faint)" stroke-width="1.2"></line>`);

      for (const v of o.xTicks) {
        bits.push(`<line x1="${p.sx(v)}" y1="${p.B}" x2="${p.sx(v)}"
          y2="${p.B + 5}" stroke="var(--ink-faint)"
          stroke-width="1.2"></line>`);
        bits.push(`<text x="${p.sx(v)}" y="${p.B + 19}" font-size="11.5"
          font-family="var(--mono)" text-anchor="middle"
          fill="var(--ink-soft)">${o.xFormat ? o.xFormat(v) : v}</text>`);
        if (o.xSub) {
          bits.push(`<text x="${p.sx(v)}" y="${p.B + 32}" font-size="9.5"
            text-anchor="middle" fill="var(--ink-faint)">${o.xSub(v)}</text>`);
        }
      }
      bits.push(`<text x="${(p.L + p.R) / 2}" y="${p.B + (o.xSub ? 54 : 42)}"
        font-size="12" text-anchor="middle"
        fill="var(--ink-soft)">${o.xLabel}</text>`);

      for (const v of o.yTicks) {
        bits.push(`<line x1="${p.L - 5}" y1="${p.sy(v)}" x2="${p.L}"
          y2="${p.sy(v)}" stroke="var(--ink-faint)"
          stroke-width="1.2"></line>`);
        bits.push(`<text x="${p.L - 10}" y="${p.sy(v) + 4}" font-size="11.5"
          font-family="var(--mono)" text-anchor="end"
          fill="var(--ink-soft)">${o.yFormat ? o.yFormat(v) : v}</text>`);
      }
      bits.push(`<text transform="translate(${o.yTitleX === undefined ? 18
        : o.yTitleX},${(p.T + p.B) / 2}) rotate(-90)" font-size="12"
        text-anchor="middle" fill="var(--ink-soft)">${o.yLabel}</text>`);

      return bits.join("");
    };

    /* A label dropped into whichever corner of the plot is furthest from
       every data point, so it never lands on a marker. `inside` says which
       corners are allowed. */
    p.cornerLabel = (allowed, screenPoints) => {
      const corners = [
        { x: p.x0, y: p.y1, px: p.L + 12, py: p.T + 20, anchor: "start" },
        { x: p.x1, y: p.y1, px: p.R - 12, py: p.T + 20, anchor: "end" },
        { x: p.x0, y: p.y0, px: p.L + 12, py: p.B - 14, anchor: "start" },
        { x: p.x1, y: p.y0, px: p.R - 12, py: p.B - 14, anchor: "end" },
      ].filter((c) => allowed(c.x, c.y));
      if (!corners.length) return null;
      const clearance = (c) => (screenPoints.length
        ? Math.min(...screenPoints.map((q) => Math.hypot(q[0] - c.px,
                                                         q[1] - c.py)))
        : Infinity);
      const scored = corners.map((c) => ({ ...c, clear: clearance(c) }));
      return scored.reduce((a, c) => (c.clear > a.clear ? c : a), scored[0]);
    };

    p.text = (c, text, fill) => (c ? `<text x="${c.px}" y="${c.py}"
      font-size="12" font-weight="600" text-anchor="${c.anchor}"
      fill="${fill}" opacity="0.9" stroke="var(--page)" stroke-width="3.5"
      paint-order="stroke">${text}</text>` : "");

    return p;
  }

  /* -------------------------------------------------------- the stepper */

  /* Wires the control bar, the tick strip and the keyboard to an array of
     frames. The page gives it a render function and never touches an index
     again. */
  function createStepper(opts) {
    const el = opts.els;
    let frames = opts.frames;
    let index = 0;
    let timer = null;

    const last = () => frames.length - 1;

    function stopPlaying() {
      if (timer) { clearInterval(timer); timer = null; }
      if (el.play) {
        el.play.textContent = "Play";
        el.play.setAttribute("aria-pressed", "false");
      }
    }

    function drawStrip() {
      if (!el.strip) return;
      const groups = [];
      let label = null;
      let open = [];
      const flush = () => {
        if (!open.length) return;
        groups.push(`<div class="pass"><span>${escape(label)}</span>${
          open.join("")}</div>`);
        open = [];
      };
      frames.forEach((frame, i) => {
        const key = opts.group ? opts.group(frame, i) : "";
        if (key !== label) { flush(); label = key; }
        const cls = ["mw-tick"];
        if (opts.marked && opts.marked(frame, i)) cls.push("update");
        if (i > index) cls.push("future");
        if (i === index) cls.push("now");
        open.push(`<button class="${cls.join(" ")}" data-i="${i}"
          aria-label="${escape(opts.tickLabel ? opts.tickLabel(frame, i)
            : `Step ${i}`)}"></button>`);
      });
      flush();
      el.strip.innerHTML = groups.join("");
    }

    function paint() {
      const frame = frames[index];
      opts.render(frame, index, api);
      drawStrip();
      if (el.count && opts.countText) {
        el.count.innerHTML = opts.countText(frame, index, frames);
      }
      const atEnd = index === last();
      if (el.start) el.start.disabled = index === 0;
      if (el.back) el.back.disabled = index === 0;
      if (el.step) el.step.disabled = atEnd;
      if (el.end) el.end.disabled = atEnd;
      if (el.play) el.play.disabled = atEnd;
      if (atEnd) stopPlaying();
    }

    function go(to) {
      index = Math.max(0, Math.min(last(), to));
      paint();
    }

    const api = {
      go,
      index: () => index,
      frames: () => frames,
      stop: stopPlaying,
      rebuild(next, startAt) {
        stopPlaying();
        frames = next;
        index = Math.max(0, Math.min(next.length - 1, startAt || 0));
        paint();
      },
      repaint: paint,
    };

    const jump = (to) => { stopPlaying(); go(to); };
    if (el.start) el.start.addEventListener("click", () => jump(0));
    if (el.back) el.back.addEventListener("click", () => jump(index - 1));
    if (el.step) el.step.addEventListener("click", () => jump(index + 1));
    if (el.end) el.end.addEventListener("click", () => jump(last()));

    if (el.play) {
      el.play.addEventListener("click", () => {
        if (timer) { stopPlaying(); return; }
        el.play.textContent = "Pause";
        el.play.setAttribute("aria-pressed", "true");
        timer = setInterval(() => {
          if (index >= last()) { stopPlaying(); return; }
          go(index + 1);
        }, opts.playMs || 900);
      });
    }

    if (el.strip) {
      el.strip.addEventListener("click", (event) => {
        const tick = event.target.closest(".mw-tick");
        if (tick) jump(Number(tick.dataset.i));
      });
    }

    if (opts.root) {
      opts.root.addEventListener("keydown", (event) => {
        const keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
        if (!keys.includes(event.key)) return;
        if (event.target.matches("select, input, textarea")) return;
        event.preventDefault();
        if (event.key === "ArrowRight") jump(index + 1);
        if (event.key === "ArrowLeft") jump(index - 1);
        if (event.key === "Home") jump(0);
        if (event.key === "End") jump(last());
      });
    }

    paint();
    return api;
  }

  /* Collects the control elements a stepper needs, by id prefix. */
  function controls(prefix) {
    const pick = (name) => document.getElementById(`${prefix}-${name}`);
    return {
      start: pick("start"), back: pick("back"), step: pick("step"),
      play: pick("play"), end: pick("end"),
      strip: pick("strip"), count: pick("count"),
    };
  }

  return {
    tidy, fmt, paren, pct, signed, escape,
    eqRow, eqTable,
    rectPoly, clipHalf, lineInRect,
    createPlot, createStepper, controls,
  };
})();
