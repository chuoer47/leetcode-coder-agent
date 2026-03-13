const output = document.getElementById("output");

function printResult(title, payload) {
  const now = new Date().toLocaleString();
  const body = JSON.stringify(payload, null, 2);
  output.textContent = `[${now}] ${title}\n${body}`;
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
  for (const numberKey of ["rag_top_k", "max_test_rounds", "timeout", "limit"]) {
    if (payload[numberKey] !== undefined) {
      payload[numberKey] = Number(payload[numberKey]);
    }
  }
  for (const boolKey of ["llm_parallel", "disable_score_agent", "debug", "refresh"]) {
    const node = form.querySelector(`input[name=\"${boolKey}\"]`);
    if (node) {
      payload[boolKey] = node.checked;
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
  const resp = await fetch(url, options);
  const text = await resp.text();
  let json;
  try {
    json = JSON.parse(text);
  } catch (err) {
    throw new Error(`响应不是 JSON，status=${resp.status} body=${text.slice(0, 300)}`);
  }
  if (!resp.ok || !json.ok) {
    const errType = json.error?.type || "HTTPError";
    const errMsg = json.error?.message || `status=${resp.status}`;
    throw new Error(`${errType}: ${errMsg}`);
  }
  return json.data;
}

async function onSubmit(form, method, url, title) {
  try {
    const payload = parseForm(form);
    printResult(`${title} (请求中)`, payload);
    const result = await requestJSON(method, url, payload);
    printResult(`${title} (完成)`, result);
  } catch (err) {
    printError(err);
  }
}

document.getElementById("run-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await onSubmit(event.currentTarget, "POST", "/api/run", "run");
});

document.getElementById("run-all-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await onSubmit(event.currentTarget, "POST", "/api/run-all", "run-all");
});

document.getElementById("fetch-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await onSubmit(event.currentTarget, "POST", "/api/fetch-leetcode", "fetch-leetcode");
});

const queryForm = document.getElementById("query-form");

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
