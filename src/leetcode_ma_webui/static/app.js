const output = document.getElementById("output");
const submitPreview = document.getElementById("submit-preview");
const submitOutputDirInput = document.getElementById("submit-output-dir");
const submitAutoBtn = document.getElementById("btn-submit-auto");

let preparedSubmission = null;
let lastSubmission = null;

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

  const numberKeys = ["rag_top_k", "max_test_rounds", "timeout", "limit"];
  numberKeys.push("poll_interval", "max_polls");
  for (const key of numberKeys) {
    if (payload[key] !== undefined) {
      payload[key] = Number(payload[key]);
    }
  }

  const boolKeys = ["llm_parallel", "disable_score_agent", "debug", "refresh", "wait"];
  for (const key of boolKeys) {
    const node = form.querySelector(`input[name=\"${key}\"]`);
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
    throw new Error(`响应不是 JSON，status=${response.status} body=${text.slice(0, 400)}`);
  }

  if (!response.ok || !json.ok) {
    const errType = json.error?.type || "HTTPError";
    const errMsg = json.error?.message || `status=${response.status}`;
    throw new Error(`${errType}: ${errMsg}`);
  }
  return json.data;
}

function updateSubmitOutputDir(value) {
  if (!value) {
    return;
  }
  submitOutputDirInput.value = value;
}

function onRunSuccess(result) {
  if (result?.output_dir) {
    updateSubmitOutputDir(result.output_dir);
  }
}

function onRunAllSuccess(result) {
  if (!result?.items || result.items.length === 0) {
    return;
  }
  const last = result.items[result.items.length - 1];
  if (last?.output_dir) {
    updateSubmitOutputDir(last.output_dir);
  }
}

function onRunLeetcodeSuccess(result) {
  if (result?.summary?.output_dir) {
    updateSubmitOutputDir(result.summary.output_dir);
  }
}

function renderSubmissionPreview(data) {
  const lines = [
    `slug: ${data.slug}`,
    `title: ${data.title}`,
    `question_id: ${data.question_id}`,
    `function_name: ${data.function_name}`,
    `lang: ${data.lang}`,
    `submit_endpoint: ${data.submit_endpoint}`,
    "",
    "--- typed_code_preview ---",
    data.typed_code_preview || "",
  ];
  submitPreview.textContent = lines.join("\n");
}

async function submitForm(form, method, url, title, callback) {
  try {
    const payload = parseForm(form);
    printResult(`${title} (请求中)`, payload);
    const result = await requestJSON(method, url, payload);
    printResult(`${title} (完成)`, result);
    if (callback) {
      callback(result);
    }
  } catch (err) {
    printError(err);
  }
}

const runForm = document.getElementById("run-form");
const runAllForm = document.getElementById("run-all-form");
const fetchForm = document.getElementById("fetch-form");
const runLeetcodeForm = document.getElementById("run-leetcode-form");
const queryForm = document.getElementById("query-form");
const prepareSubmitForm = document.getElementById("prepare-submit-form");

runForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "POST", "/api/run", "run", onRunSuccess);
});

runAllForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "POST", "/api/run-all", "run-all", onRunAllSuccess);
});

fetchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "POST", "/api/fetch-leetcode", "fetch-leetcode");
});

runLeetcodeForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitForm(event.currentTarget, "POST", "/api/run-leetcode", "run-leetcode", onRunLeetcodeSuccess);
});

prepareSubmitForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = parseForm(event.currentTarget);
    printResult("prepare-submit (请求中)", payload);
    const result = await requestJSON("POST", "/api/prepare-submit", payload);
    preparedSubmission = result;
    lastSubmission = null;
    renderSubmissionPreview(result);
    submitAutoBtn.disabled = false;
    printResult("prepare-submit (完成)", {
      slug: result.slug,
      question_id: result.question_id,
      output_dir: result.output_dir,
      submit_endpoint: result.submit_endpoint,
    });
  } catch (err) {
    printError(err);
  }
});

submitAutoBtn.addEventListener("click", async () => {
  const payload = parseForm(prepareSubmitForm);
  if (!payload.output_dir) {
    printError(new Error("请先填写 output_dir"));
    return;
  }

  try {
    printResult("submit-leetcode-auto (请求中)", {
      output_dir: payload.output_dir,
      url_or_slug: payload.url_or_slug || "",
      lang: payload.lang || "python3",
      wait: payload.wait !== false,
    });
    const result = await requestJSON("POST", "/api/submit-leetcode-auto", payload);
    lastSubmission = result.submitted || null;
    if (result.prepared) {
      preparedSubmission = result.prepared;
      renderSubmissionPreview(result.prepared);
    }
    printResult("submit-leetcode-auto (完成)", result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-health").addEventListener("click", async () => {
  try {
    const data = await requestJSON("GET", "/api/health");
    printResult("health", data);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-runs").addEventListener("click", async () => {
  try {
    const payload = parseForm(queryForm);
    const data = await requestJSON("GET", `/api/list-runs?limit=${payload.limit || 20}`);
    printResult("list-runs", data);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-trend").addEventListener("click", async () => {
  try {
    const payload = parseForm(queryForm);
    const data = await requestJSON("GET", `/api/score-trend?limit=${payload.limit || 20}`);
    printResult("score-trend", data);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-clear").addEventListener("click", () => {
  output.textContent = "已清空。";
});
