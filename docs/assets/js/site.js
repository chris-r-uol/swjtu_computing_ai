/* Shared site code: theme, navigation, and a small markdown renderer.
   No framework, no build step. Everything here runs straight from the file.

   SWJTU x ITS Leeds — Computing with AI
*/

/* ------------------------------------------------------------------ theme */

(function theme() {
  const KEY = "cwai-theme";
  let saved = null;
  try {
    saved = localStorage.getItem(KEY);
  } catch (e) {
    /* private browsing, blocked storage — the OS preference still applies */
  }
  if (saved === "dark" || saved === "light") {
    document.documentElement.setAttribute("data-theme", saved);
  }

  window.toggleTheme = function () {
    const now = document.documentElement.getAttribute("data-theme");
    const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const current = now || (dark ? "dark" : "light");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try {
      localStorage.setItem(KEY, next);
    } catch (e) {
      /* nothing to do; the page still looks right for this visit */
    }
  };
})();

/* ------------------------------------------------------- page furniture */

const NAV = [
  ["index.html", "Home"],
  ["contents.html", "Contents"],
  ["exercises.html", "Exercises"],
  ["ideas.html", "Ideas"],
  ["data.html", "The data"],
  ["setup.html", "Setup"],
];

function basePrefix() {
  // Pages in docs/pages/ need to climb one level to reach the root.
  return window.location.pathname.includes("/pages/") ? "../" : "";
}

function buildHeader() {
  const host = document.querySelector("[data-site-head]");
  if (!host) return;

  const base = basePrefix();
  const here = window.location.pathname.split("/").pop() || "index.html";

  const links = NAV.map(([href, label]) => {
    const current = href === here ? ' aria-current="page"' : "";
    return `<a href="${base}${href}"${current}>${label}</a>`;
  }).join("");

  host.innerHTML = `
    <div class="wrap">
      <a class="site-title" href="${base}index.html">
        Computing with AI
        <span>SWJTU &times; ITS Leeds</span>
      </a>
      <nav class="site-nav">
        ${links}
        <button class="theme-toggle" onclick="toggleTheme()"
                aria-label="Switch between light and dark">&#9680;</button>
      </nav>
    </div>`;
}

function buildFooter() {
  const host = document.querySelector("[data-site-foot]");
  if (!host) return;
  const base = basePrefix();
  host.innerHTML = `
    <div class="wrap">
      <p><strong>Computing with AI</strong> — Southwest Jiaotong University
         and the Institute for Transport Studies, University of Leeds.</p>
      <p>Every hint and answer on this site comes from the same files the
         notebooks read, so the two can never disagree.
         <a href="${base}data.html">Data sources and licences</a>.</p>
      <p>Road safety data contains public sector information licensed under
         the Open Government Licence v3.0. Map data &copy; OpenStreetMap
         contributors, ODbL.</p>
    </div>`;
}

/* -------------------------------------------------------------- markdown */

/* A deliberately small markdown renderer. It handles what the exercise bank
   actually uses: headings, bold, italic, inline code, fenced code, lists,
   tables, blockquotes and links. It is not a general parser and does not
   try to be — a full one would be more code than the rest of this site. */

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function inline(text) {
  let out = escapeHtml(text);
  // Inline code first, so nothing inside it gets further formatting.
  const codes = [];
  out = out.replace(/`([^`]+)`/g, (match, body) => {
    codes.push(body);
    return `\u0000${codes.length - 1}\u0000`;
  });
  out = out.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  out = out.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,
                    '<a href="$2" rel="noopener">$1</a>');
  out = out.replace(/&lt;(https?:\/\/[^\s>]+)&gt;/g,
                    '<a href="$1" rel="noopener">$1</a>');
  out = out.replace(/\u0000(\d+)\u0000/g,
                    (match, index) => `<code>${codes[Number(index)]}</code>`);
  return out;
}

function renderMarkdown(source) {
  if (!source) return "";
  const lines = String(source).replace(/\r\n/g, "\n").split("\n");
  const html = [];
  let index = 0;

  const isTableRule = (line) => /^\s*\|?[\s:-]*-[-\s:|]*\|?\s*$/.test(line)
                                && line.includes("-");

  while (index < lines.length) {
    const line = lines[index];

    // Fenced code
    if (/^\s*```/.test(line)) {
      const body = [];
      index += 1;
      while (index < lines.length && !/^\s*```/.test(lines[index])) {
        body.push(lines[index]);
        index += 1;
      }
      index += 1;
      html.push(`<pre><code>${escapeHtml(body.join("\n"))}</code></pre>`);
      continue;
    }

    // Blank
    if (!line.trim()) { index += 1; continue; }

    // Heading
    const heading = line.match(/^(#{1,5})\s+(.*)$/);
    if (heading) {
      const level = Math.min(heading[1].length + 1, 5);
      html.push(`<h${level}>${inline(heading[2])}</h${level}>`);
      index += 1;
      continue;
    }

    // Table
    if (line.includes("|") && index + 1 < lines.length
        && isTableRule(lines[index + 1])) {
      const cells = (row) => row.replace(/^\s*\|/, "").replace(/\|\s*$/, "")
                                .split("|").map((c) => c.trim());
      const head = cells(line);
      index += 2;
      const body = [];
      while (index < lines.length && lines[index].includes("|")
             && lines[index].trim()) {
        body.push(cells(lines[index]));
        index += 1;
      }
      html.push(
        `<table><thead><tr>${
          head.map((c) => `<th>${inline(c)}</th>`).join("")
        }</tr></thead><tbody>${
          body.map((row) => `<tr>${
            row.map((c) => `<td>${inline(c)}</td>`).join("")
          }</tr>`).join("")
        }</tbody></table>`);
      continue;
    }

    // Blockquote
    if (/^\s*>\s?/.test(line)) {
      const body = [];
      while (index < lines.length && /^\s*>\s?/.test(lines[index])) {
        body.push(lines[index].replace(/^\s*>\s?/, ""));
        index += 1;
      }
      html.push(`<blockquote>${renderMarkdown(body.join("\n"))}</blockquote>`);
      continue;
    }

    // Lists
    const bullet = /^\s*[-*]\s+/;
    const numbered = /^\s*\d+\.\s+/;
    if (bullet.test(line) || numbered.test(line)) {
      const ordered = numbered.test(line);
      const pattern = ordered ? numbered : bullet;
      const items = [];
      while (index < lines.length && pattern.test(lines[index])) {
        let item = lines[index].replace(pattern, "");
        index += 1;
        // Continuation lines, indented under the bullet.
        while (index < lines.length && /^\s{2,}\S/.test(lines[index])
               && !pattern.test(lines[index])) {
          item += " " + lines[index].trim();
          index += 1;
        }
        items.push(`<li>${inline(item)}</li>`);
      }
      const tag = ordered ? "ol" : "ul";
      html.push(`<${tag}>${items.join("")}</${tag}>`);
      continue;
    }

    // Paragraph
    const paragraph = [];
    while (index < lines.length && lines[index].trim()
           && !/^\s*```/.test(lines[index])
           && !/^(#{1,5})\s/.test(lines[index])
           && !bullet.test(lines[index]) && !numbered.test(lines[index])
           && !/^\s*>\s?/.test(lines[index])) {
      paragraph.push(lines[index].trim());
      index += 1;
    }
    if (paragraph.length) {
      html.push(`<p>${inline(paragraph.join(" "))}</p>`);
    }
  }

  return html.join("\n");
}

/* ------------------------------------------------------------ data access */

let exerciseCache = null;

async function loadExercises() {
  if (exerciseCache) return exerciseCache;
  const base = basePrefix();
  const response = await fetch(`${base}data/exercises.json`);
  if (!response.ok) {
    throw new Error(
      `Could not load the exercise data (${response.status}). ` +
      `If you are running this site locally, serve it with ` +
      `"python -m http.server" rather than opening the file directly.`);
  }
  exerciseCache = await response.json();
  return exerciseCache;
}

/* ------------------------------------------------- notebook <-> website */

/* The single most common complaint about a course with two surfaces is not
   knowing which part of one matches which part of the other. These helpers
   render that link from the map tools/build.py derives out of the notebook
   sources, so what the site claims is always what the notebook contains. */

function notebookNumber(filename) {
  const match = /^(\d+)_/.exec(filename || "");
  return match ? match[1] : "";
}

/** "Notebook 01 · section 5 — Loops do something to every item" */
function whereLabel(where) {
  if (!where) return "";
  const number = notebookNumber(where.notebook);
  const section = where.section ? ` &middot; section ${where.section}` : "";
  return `Notebook ${number}${section} &mdash; ${escapeHtml(where.heading)}`;
}

/** The box at the top of an explainer saying which section it belongs to. */
async function mountExplainerContext(host) {
  const id = host.dataset.explainer;
  let data;
  try {
    data = await loadExercises();
  } catch (error) {
    return;                       // the page is still perfectly readable
  }

  let found = null;
  for (const notebook of data.notebooks || []) {
    for (const section of notebook.sections || []) {
      if (section.explainer && section.explainer.id === id) {
        found = { notebook, section };
      }
    }
  }
  if (!found) return;

  const { notebook, section } = found;
  const number = notebookNumber(notebook.notebook);
  const exercises = (section.exercises || []).map((exerciseId) =>
    `<a href="../exercise.html?id=${encodeURIComponent(exerciseId)}">${exerciseId}</a>`
  ).join(", ");

  host.className = "note";
  host.innerHTML = `
    <strong>Where this fits</strong>
    <p style="margin:0.3rem 0 0">
      This page goes with <strong>notebook
      ${escapeHtml(notebook.notebook)}</strong>, section
      <strong>${section.number}</strong> &mdash;
      &ldquo;${escapeHtml(section.heading)}&rdquo;.
      In the notebook that section calls
      <code>see_also("${escapeHtml(id)}")</code>, which links back here.
    </p>
    ${exercises ? `<p style="margin:0.4rem 0 0">
      Exercise in that section: ${exercises}
    </p>` : ""}
    <p style="margin:0.4rem 0 0;font-size:0.88rem">
      <a href="../contents.html#nb-${number}">See the whole of notebook
      ${number}</a>
    </p>`;
}

/** The grids of pages on the home page, built from the map so a new page
    appears the moment it is declared. `kind` decides which grid it lands
    in: the explainers follow the notebooks section by section, the model
    pages follow a model from end to end. */
async function mountExplainerGrid(host, kind) {
  let data;
  try {
    data = await loadExercises();
  } catch (error) {
    host.innerHTML = `<p>${error.message}</p>`;
    return;
  }

  const wanted = kind || "explainer";
  const cards = [];
  for (const notebook of data.notebooks || []) {
    for (const section of notebook.sections || []) {
      const page = section.explainer;
      if (!page) continue;
      if ((page.kind || "explainer") !== wanted) continue;
      const number = notebookNumber(notebook.notebook);
      cards.push(`
        <a class="card" href="${page.page}">
          <div class="meta">Notebook ${number} &middot; section ${
            section.number}</div>
          <h3>${escapeHtml(page.title)}</h3>
          <p>${escapeHtml(page.does || "")}</p>
        </a>`);
    }
  }
  host.innerHTML = cards.join("");
}

const SESSION_NAMES = {
  "tutorial-1": "Tutorial 1 — Python foundations",
  "tutorial-2": "Tutorial 2 — Working with AI",
  "tutorial-3": "Tutorial 3 — Neural networks",
  "self-study": "Self-study — Choosing a model",
  "studio-a": "Studio A — Build it",
  "studio-b": "Studio B — Make it good",
};

const DIFFICULTY_NAMES = { 1: "warm-up", 2: "normal", 3: "stretch" };

document.addEventListener("DOMContentLoaded", () => {
  buildHeader();
  buildFooter();
  document.querySelectorAll("[data-explainer]")
    .forEach((host) => mountExplainerContext(host));
  const grid = document.querySelector("[data-explainer-grid]");
  if (grid) mountExplainerGrid(grid, "explainer");
  const models = document.querySelector("[data-model-grid]");
  if (models) mountExplainerGrid(models, "model");
});
