/* The exercise browser: search, filter, list. */

const state = { query: "", session: null, difficulty: null, skill: null };
let allExercises = [];

function matches(exercise) {
  if (state.session && exercise.session !== state.session) return false;
  if (state.difficulty && exercise.difficulty !== state.difficulty) return false;
  if (state.skill && !(exercise.skills || []).includes(state.skill)) return false;

  if (state.query) {
    const haystack = [
      exercise.id, exercise.title, exercise.brief,
      (exercise.skills || []).join(" "),
    ].join(" ").toLowerCase();
    return state.query.toLowerCase().split(/\s+/)
      .every((word) => haystack.includes(word));
  }
  return true;
}

function render() {
  const list = document.getElementById("list");
  const count = document.getElementById("count");
  const shown = allExercises.filter(matches);

  count.textContent = shown.length === allExercises.length
    ? `${shown.length} exercises`
    : `${shown.length} of ${allExercises.length} exercises`;

  if (!shown.length) {
    list.innerHTML = `
      <li class="ex-item">
        <p>Nothing matches that. Try clearing a filter.</p>
      </li>`;
    return;
  }

  let currentSession = null;
  const parts = [];

  for (const exercise of shown) {
    if (exercise.session !== currentSession) {
      currentSession = exercise.session;
      parts.push(
        `<li><h2 style="margin:1.8rem 0 0.2rem;font-size:1.05rem">${
          SESSION_NAMES[currentSession] || currentSession
        }</h2></li>`);
    }
    const where = exercise.runtime === "browser"
      ? '<span class="tag">runs here</span>'
      : '<span class="tag">Codespace</span>';
    parts.push(`
      <li class="ex-item">
        <div style="flex:1 1 20rem">
          <a href="exercise.html?id=${encodeURIComponent(exercise.id)}">${
            exercise.title
          }</a>
          <div class="ex-id">${exercise.id}</div>
        </div>
        <div class="ex-meta">
          ${where}
          <span class="tag d${exercise.difficulty}">${
            DIFFICULTY_NAMES[exercise.difficulty]
          }</span>
          <span>${exercise.time_minutes} min</span>
        </div>
      </li>`);
  }

  list.innerHTML = parts.join("");
}

function chipRow(host, values, key, labeller) {
  host.innerHTML = values.map((value) => `
    <button class="chip" data-value="${value}" aria-pressed="false">${
      labeller ? labeller(value) : value
    }</button>`).join("");

  host.addEventListener("click", (event) => {
    const chip = event.target.closest(".chip");
    if (!chip) return;
    const value = chip.dataset.value;
    const parsed = key === "difficulty" ? Number(value) : value;
    state[key] = state[key] === parsed ? null : parsed;
    host.querySelectorAll(".chip").forEach((other) => {
      other.setAttribute("aria-pressed",
        String(state[key] !== null && String(state[key]) === other.dataset.value));
    });
    render();
  });
}

async function start() {
  let data;
  try {
    data = await loadExercises();
  } catch (error) {
    document.getElementById("list").innerHTML =
      `<li class="ex-item"><p>${error.message}</p></li>`;
    return;
  }

  allExercises = data.exercises;

  chipRow(document.getElementById("session-chips"),
          Object.keys(SESSION_NAMES), "session",
          (value) => SESSION_NAMES[value].split(" — ")[0]);

  chipRow(document.getElementById("difficulty-chips"),
          [1, 2, 3], "difficulty",
          (value) => DIFFICULTY_NAMES[value]);

  const topSkills = Object.keys(data.skills).slice(0, 14);
  chipRow(document.getElementById("skill-chips"), topSkills, "skill");

  const search = document.getElementById("search");
  search.addEventListener("input", () => {
    state.query = search.value;
    render();
  });

  render();
}

document.addEventListener("DOMContentLoaded", start);
