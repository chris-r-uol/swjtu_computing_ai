/* The contents page: the notebooks, section by section.

   Everything here comes from docs/data/exercises.json, which tools/build.py
   derives by reading the notebook sources. Nothing is written twice. */

const SESSION_OF_NOTEBOOK = {
  "00": "Before you start",
  "01": "Tutorial 1 — Python foundations",
  "02": "Tutorial 1 — Python foundations",
  "03": "Tutorial 2 — Working with AI",
  "04": "Tutorial 2 — Working with AI",
  "05": "Tutorial 3 — Neural networks",
  "06": "Tutorial 3 — Neural networks",
  "07": "Tutorial 3 — Neural networks",
  "08": "Self-study — Choosing a model",
  "09": "Studio A — Build something",
  "10": "Studio B — Make it good",
  "11": "After the module",
};

function sectionRow(section, bank) {
  const bits = [];

  for (const id of section.exercises || []) {
    const exercise = bank[id];
    if (!exercise) continue;
    const level = DIFFICULTY_NAMES[exercise.difficulty];
    bits.push(
      `<a class="ex" href="exercise.html?id=${encodeURIComponent(id)}"
          title="${escapeHtml(exercise.title)} — ${level}, about ${
            exercise.time_minutes} minutes">
         <span class="tag d${exercise.difficulty}"
               style="padding:0 0.3rem">${level}</span>
         ${escapeHtml(exercise.title)}
       </a>`);
  }

  if (section.explainer) {
    bits.push(
      `<a class="exp" href="${section.explainer.page}"
          title="${escapeHtml(section.explainer.does || "")}">
         interactive &mdash; ${escapeHtml(section.explainer.title)}
       </a>`);
  }

  const empty = bits.length ? "" : " empty";
  const number = section.number === null ? "" : section.number;

  return `
    <div class="sec${empty}">
      <div class="num">${number}</div>
      <div>
        <div class="head">${escapeHtml(section.heading)}</div>
        ${bits.length ? `<div class="bits">${bits.join("")}</div>` : ""}
      </div>
    </div>`;
}

async function start() {
  const host = document.getElementById("contents");

  let data;
  try {
    data = await loadExercises();
  } catch (error) {
    host.innerHTML = `<p>${error.message}</p>`;
    return;
  }

  const bank = Object.fromEntries(data.exercises.map((e) => [e.id, e]));
  const parts = [];
  let currentSession = null;

  for (const notebook of data.notebooks || []) {
    const number = notebookNumber(notebook.notebook);
    const session = SESSION_OF_NOTEBOOK[number] || "";

    if (session !== currentSession) {
      currentSession = session;
      parts.push(`<h2 id="s-${number}">${escapeHtml(session)}</h2>`);
    }

    const rows = (notebook.sections || []).map((s) => sectionRow(s, bank));
    const exerciseCount = (notebook.sections || [])
      .reduce((total, s) => total + (s.exercises || []).length, 0);

    parts.push(`
      <section class="nb" id="nb-${number}">
        <header>
          <h3>${escapeHtml(notebook.title)}</h3>
          <div class="file">notebooks/${escapeHtml(notebook.notebook)}
            &middot; ${notebook.sections.length} sections
            &middot; ${exerciseCount} exercise${exerciseCount === 1 ? "" : "s"}
          </div>
        </header>
        ${rows.join("")}
      </section>`);
  }

  host.innerHTML = parts.join("");

  // Allow #nb-01 links from the explainer pages to land properly.
  if (window.location.hash) {
    const target = document.querySelector(window.location.hash);
    if (target) target.scrollIntoView({ block: "start" });
  }
}

document.addEventListener("DOMContentLoaded", start);
