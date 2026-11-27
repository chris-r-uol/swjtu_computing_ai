/* One exercise: the task, a hint ladder, the answer, and somewhere to run it.

   The hints reveal one at a time. That is deliberate: a page showing all
   three at once is a page where everybody reads all three. */

function parameter(name) {
  return new URLSearchParams(window.location.search).get(name);
}

function hintLadder(host, hints) {
  let shown = 0;

  function paint() {
    const revealed = hints.slice(0, shown).map((hint, index) => `
      <div class="hint">
        <h4>Hint ${index + 1} of ${hints.length}</h4>
        ${renderMarkdown(hint)}
      </div>`).join("");

    const more = shown < hints.length
      ? `<button class="reveal" data-more>${
          shown === 0 ? "Give me a hint" : "I am still stuck"
        }</button>`
      : `<p style="font-size:0.88rem;color:var(--ink-faint);margin:0">
           That is the last hint. Have a go, then look at the answer.</p>`;

    host.innerHTML = `<div class="hint-stack">${revealed}</div>${more}`;
    const button = host.querySelector("[data-more]");
    if (button) {
      button.addEventListener("click", () => { shown += 1; paint(); });
    }
  }

  paint();
}

function answerPanel(host, exercise) {
  host.innerHTML = `
    <div class="reveal-row">
      <button class="reveal accent" data-show>Show the answer</button>
    </div>
    <div data-body hidden></div>`;

  const body = host.querySelector("[data-body]");

  host.querySelector("[data-show]").addEventListener("click", (event) => {
    event.target.closest(".reveal-row").remove();
    body.hidden = false;
    body.innerHTML = `
      <h2>The answer</h2>
      <pre><code>${escapeHtml(exercise.solution.trimEnd())}</code></pre>
      <h2>Why it works</h2>
      ${renderMarkdown(exercise.walkthrough)}
      ${exercise.discussion ? `
        <div class="note accent">
          <strong>Something to think about</strong>
          ${renderMarkdown(exercise.discussion)}
        </div>` : ""}`;
  });
}

async function start() {
  const id = parameter("id");
  const host = document.getElementById("exercise");

  let data;
  try {
    data = await loadExercises();
  } catch (error) {
    host.innerHTML = `<p>${error.message}</p>`;
    return;
  }

  const exercise = data.exercises.find((candidate) => candidate.id === id);

  if (!exercise) {
    host.innerHTML = `
      <h1>Not found</h1>
      <p>There is no exercise called <code>${escapeHtml(id || "")}</code>.</p>
      <p><a href="exercises.html">See all the exercises</a>.</p>`;
    return;
  }

  document.title = `${exercise.title} — Computing with AI`;

  host.innerHTML = `
    <p class="crumbs">
      <a href="exercises.html">Exercises</a> &rsaquo;
      ${SESSION_NAMES[exercise.session] || exercise.session}
    </p>

    <h1>${exercise.title}</h1>

    <div class="chips">
      <span class="tag d${exercise.difficulty}">${
        DIFFICULTY_NAMES[exercise.difficulty]}</span>
      <span class="tag">about ${exercise.time_minutes} minutes</span>
      ${(exercise.skills || []).map((s) => `<span class="tag">${s}</span>`).join("")}
    </div>

    <div class="prose">${renderMarkdown(exercise.brief)}</div>

    ${exercise.rubric ? `
      <div class="note">
        <strong>A good answer does all of these</strong>
        <ul>${exercise.rubric.map((r) => `<li>${inline(r)}</li>`).join("")}</ul>
      </div>` : ""}

    <h2>Have a go</h2>
    <div id="runner"></div>

    <h2>Hints</h2>
    <p style="font-size:0.92rem;color:var(--ink-soft)">
      Each one is a little more specific. Try something wrong first — that is
      where the learning happens.
    </p>
    <div id="hints"></div>

    <div id="answer" style="margin-top:2rem"></div>

    <hr>
    <p style="font-size:0.9rem;color:var(--ink-faint)">
      In the Codespace this is
      <code>notebooks/${exercise.notebook}</code>, where you can also run
      <code>hint("${exercise.id}")</code> and
      <code>solution("${exercise.id}")</code> — the same words you see here,
      read from the same file.
    </p>`;

  mountRunner(document.getElementById("runner"), exercise);
  hintLadder(document.getElementById("hints"), exercise.hints || []);
  answerPanel(document.getElementById("answer"), exercise);
}

document.addEventListener("DOMContentLoaded", start);
