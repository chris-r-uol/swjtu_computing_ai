/* Running Python in the browser, with Pyodide.

   Design notes, because they matter for this course:

   1. Pyodide is loaded LAZILY — only when somebody presses Run. The rest of
      the site (hints, answers, explanations) works with no download at all.

   2. If the download fails, the page says so plainly and points at the
      Codespace. Students in Chengdu may not reach a CDN reliably, and a
      broken "Run" button with no explanation is worse than no button.

   3. Only exercises marked `runtime: browser` get a Run button. Those are
      pure Python with no imports, so Pyodide needs no extra packages and
      starts in a few seconds.
*/

const PYODIDE_VERSION = "0.29.5";
const PYODIDE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
const LOAD_TIMEOUT_MS = 45000;

let pyodidePromise = null;

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const tag = document.createElement("script");
    tag.src = src;
    tag.onload = () => resolve();
    tag.onerror = () => reject(new Error(`could not load ${src}`));
    document.head.appendChild(tag);
  });
}

function withTimeout(promise, ms, message) {
  return Promise.race([
    promise,
    new Promise((_, reject) =>
      setTimeout(() => reject(new Error(message)), ms)),
  ]);
}

async function ensurePyodide(onStatus = () => {}) {
  if (pyodidePromise) return pyodidePromise;

  pyodidePromise = (async () => {
    onStatus("starting Python… (a few seconds, the first time only)");
    try {
      if (typeof loadPyodide === "undefined") {
        await withTimeout(loadScript(`${PYODIDE_URL}pyodide.js`),
                          LOAD_TIMEOUT_MS,
                          "timed out while fetching Python");
      }
      const pyodide = await withTimeout(
        loadPyodide({ indexURL: PYODIDE_URL }),
        LOAD_TIMEOUT_MS,
        "timed out while starting Python");
      onStatus("");
      return pyodide;
    } catch (error) {
      pyodidePromise = null;   // allow a retry
      throw error;
    }
  })();

  return pyodidePromise;
}

/* The message shown when Pyodide cannot be reached. Honest and useful
   rather than a shrug. */
function unreachableMessage() {
  return [
    "Python could not start in this browser.",
    "",
    "This usually means the page could not reach the server that hosts it.",
    "That happens on some networks, and it is not something you did wrong.",
    "",
    "Everything else on this page still works: the task, the hints and the",
    "answer are all here.",
    "",
    "To run code, use the Codespace instead. It has the full environment,",
    "the data files, and the automatic checking built in.",
  ].join("\n");
}

const CAPTURE_PRELUDE = `
import sys, io, traceback

class _Tee(io.StringIO):
    pass

_captured = _Tee()
_real_stdout = sys.stdout
sys.stdout = _captured
`;

const CAPTURE_EPILOGUE = `
sys.stdout = _real_stdout
_captured.getvalue()
`;

/**
 * Run some Python and return { ok, output, error }.
 * Anything printed is captured; an exception is formatted like a traceback.
 */
async function runPython(code, onStatus = () => {}) {
  let pyodide;
  try {
    pyodide = await ensurePyodide(onStatus);
  } catch (error) {
    return { ok: false, output: "", error: unreachableMessage(),
             unreachable: true };
  }

  const program = `${CAPTURE_PRELUDE}
try:
    exec(compile(${JSON.stringify(code)}, "<your code>", "exec"), {"__name__": "__main__"})
    _error = None
except Exception:
    _error = traceback.format_exc()
${CAPTURE_EPILOGUE}`;

  try {
    const output = await pyodide.runPythonAsync(program);
    const error = pyodide.globals.get("_error");
    return {
      ok: !error,
      output: output || "",
      error: error || "",
    };
  } catch (error) {
    return { ok: false, output: "", error: String(error) };
  }
}

/**
 * Run the student's code, then run the exercise's check assertions against
 * whatever it defined. Same checks the notebook uses, same source file.
 */
async function runWithChecks(code, checks, onStatus = () => {}) {
  if (!checks) return runPython(code, onStatus);

  let pyodide;
  try {
    pyodide = await ensurePyodide(onStatus);
  } catch (error) {
    return { ok: false, output: "", error: unreachableMessage(),
             unreachable: true };
  }

  const program = `${CAPTURE_PRELUDE}
_scope = {"__name__": "__main__"}
_error = None
_checked = False
try:
    exec(compile(${JSON.stringify(code)}, "<your code>", "exec"), _scope)
except Exception:
    _error = traceback.format_exc()

if _error is None:
    try:
        exec(compile(${JSON.stringify(checks)}, "<checks>", "exec"), _scope)
        _checked = True
    except AssertionError as _problem:
        _error = "Not quite yet.\\n\\n" + (str(_problem) or
                 "One of the checks did not hold.") + \\
                 "\\n\\nTry the next hint."
    except NameError as _problem:
        _error = ("Something is missing.\\n\\n" + str(_problem) +
                  "\\n\\nThe check expects a variable your code has not "
                  "made yet.")
    except Exception:
        _error = traceback.format_exc()
${CAPTURE_EPILOGUE}`;

  try {
    const output = await pyodide.runPythonAsync(program);
    const error = pyodide.globals.get("_error");
    const checked = pyodide.globals.get("_checked");
    return {
      ok: !error,
      passed: Boolean(checked),
      output: output || "",
      error: error || "",
    };
  } catch (error) {
    return { ok: false, output: "", error: String(error) };
  }
}

/**
 * Wire up a code editor, a Run button and an output panel.
 * `exercise` is an entry from exercises.json.
 */
function mountRunner(host, exercise) {
  if (exercise.runtime !== "browser") {
    host.innerHTML = `
      <div class="note">
        <strong>This one needs the Codespace.</strong>
        It uses the course data files or PyTorch, which are too large to run
        in a browser. Open
        <code>notebooks/${exercise.notebook}</code> and look for
        <code>${exercise.id}</code>.
      </div>`;
    return;
  }

  const starter = exercise.starter || "";
  host.innerHTML = `
    <div class="runner">
      <label for="editor" style="font-size:0.85rem;color:var(--ink-soft)">
        Write your answer here, then press Run.
      </label>
      <textarea id="editor" spellcheck="false"></textarea>
      <div class="reveal-row">
        <button class="reveal accent" data-run>Run and check</button>
        <button class="reveal" data-reset>Reset</button>
        <span class="run-status" data-status></span>
      </div>
      <div class="run-out" data-out>Nothing has run yet.</div>
    </div>`;

  const editor = host.querySelector("textarea");
  const output = host.querySelector("[data-out]");
  const status = host.querySelector("[data-status]");
  const runButton = host.querySelector("[data-run]");

  editor.value = starter;

  host.querySelector("[data-reset]").addEventListener("click", () => {
    editor.value = starter;
    output.className = "run-out";
    output.textContent = "Back to the starting code.";
  });

  // Tab should indent, not jump to the next control.
  editor.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    event.preventDefault();
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    editor.value = `${editor.value.slice(0, start)}    ${editor.value.slice(end)}`;
    editor.selectionStart = editor.selectionEnd = start + 4;
  });

  runButton.addEventListener("click", async () => {
    runButton.disabled = true;
    output.className = "run-out";
    output.textContent = "Running…";

    const result = await runWithChecks(
      editor.value, exercise.check,
      (message) => { status.textContent = message; });

    status.textContent = "";
    runButton.disabled = false;

    const printed = result.output ? result.output.trimEnd() : "";

    if (result.unreachable) {
      output.className = "run-out error";
      output.textContent = result.error;
      return;
    }

    if (result.ok) {
      output.className = "run-out pass";
      const tick = exercise.check
        ? "\n\nCorrect — every check passed."
        : "";
      output.textContent = (printed || "(your code printed nothing)") + tick;
    } else {
      output.className = "run-out error";
      output.textContent = (printed ? printed + "\n\n" : "") + result.error;
    }
  });
}
