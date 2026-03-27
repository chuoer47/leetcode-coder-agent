const API_BASE = "/mini-codex4lc/api";

const output = document.getElementById("output");
const submitPreview = document.getElementById("submit-preview");
const submitOutputDirInput = document.getElementById("submit-output-dir");
const submitAutoBtn = document.getElementById("btn-submit-auto");

function printResult(title, payload) {
  const now = new Date().toLocaleString();
  output.textContent = `[${now}] ${title}\n${JSON.stringify(payload, null, 2)}`;
}

function printError(err) {
  const now = new Date().toLocaleString();
  output.textContent = `[${now}] ERROR\n${err.message || String(err)}`;
}

function parseForm(form) {
  const data = new FormData(form);
  const payload = {};
  for (const [key, value] of data.entries()) {
    if (value === "") {
      continue;
    }
    payload[key] = value;
  }

  const numberKeys = [
    "max_steps",
    "max_tool_errors",
    "observation_window",
    "observation_preview_chars",
    "memory_top_k",
    "timeout",
    "poll_interval",
    "max_polls",
  ];
  for (const key of numberKeys) {
    if (payload[key] !== undefined) {
      payload[key] = Number(payload[key]);
    }
  }

  const boolKeys = ["enable_duel", "disable_memory", "debug", "refresh", "wait"];
  for (const key of boolKeys) {
    const node = form.querySelector(`input[name="${key}"]`);
    if (node) {
      payload[key] = node.checked;
    }
  }
  return payload;
}

async function requestJSON(method, url, payload) {
  const options = { method, headers: {} };
  if (payload !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(url, options);
  const text = await response.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch (_err) {
    throw new Error(`响应不是 JSON，status=${response.status} body=${text.slice(0, 300)}`);
  }
  if (!response.ok || !json.ok) {
    throw new Error(`${json.error?.type || "HTTPError"}: ${json.error?.message || response.status}`);
  }
  return json.data;
}

function updateSubmitOutputDir(value) {
  if (value) {
    submitOutputDirInput.value = value;
  }
}

function renderSubmissionPreview(data) {
  submitPreview.textContent = [
    `slug: ${data.slug}`,
    `title: ${data.title}`,
    `question_id: ${data.question_id}`,
    `function_name: ${data.function_name}`,
    `lang: ${data.lang}`,
    `submit_endpoint: ${data.submit_endpoint}`,
    "",
    "--- typed_code_preview ---",
    data.typed_code_preview || "",
  ].join("\n");
}

async function submitForm(form, path, title, callback) {
  try {
    const payload = parseForm(form);
    printResult(`${title} (请求中)`, payload);
    const result = await requestJSON("POST", `${API_BASE}${path}`, payload);
    printResult(`${title} (完成)`, result);
    if (callback) {
      callback(result);
    }
  } catch (err) {
    printError(err);
  }
}

document.getElementById("run-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "/run", "run", (result) => updateSubmitOutputDir(result.output_dir));
});

document.getElementById("fetch-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "/fetch-leetcode", "fetch-leetcode");
});

document.getElementById("run-leetcode-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "/run-leetcode", "run-leetcode", (result) => {
    updateSubmitOutputDir(result.summary?.output_dir || "");
  });
});

const prepareSubmitForm = document.getElementById("prepare-submit-form");
prepareSubmitForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = parseForm(event.currentTarget);
    printResult("prepare-submit (请求中)", payload);
    const result = await requestJSON("POST", `${API_BASE}/prepare-submit`, payload);
    renderSubmissionPreview(result);
    submitAutoBtn.disabled = false;
    printResult("prepare-submit (完成)", result);
  } catch (err) {
    printError(err);
  }
});

submitAutoBtn.addEventListener("click", async () => {
  try {
    const payload = parseForm(prepareSubmitForm);
    printResult("submit-leetcode-auto (请求中)", payload);
    const result = await requestJSON("POST", `${API_BASE}/submit-leetcode-auto`, payload);
    if (result.prepared) {
      renderSubmissionPreview(result.prepared);
    }
    printResult("submit-leetcode-auto (完成)", result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-health").addEventListener("click", async () => {
  try {
    const result = await requestJSON("GET", `${API_BASE}/health`);
    printResult("health", result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-clear").addEventListener("click", () => {
  output.textContent = "已清空。";
});
