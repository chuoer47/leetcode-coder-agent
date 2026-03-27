const output = document.getElementById("output");
const submitPreview = document.getElementById("submit-preview");
const submitOutputDirInput = document.getElementById("submit-output-dir");
const submitAutoBtn = document.getElementById("btn-submit-auto");
const baselineSummary = document.getElementById("baseline-summary");
const baselineDetailPreview = document.getElementById("baseline-detail-preview");
const benchmarkSummary = document.getElementById("benchmark-summary");
const benchmarkReportPreview = document.getElementById("benchmark-report-preview");

const RUNTIME_API = {
  multi: {
    run: "/api/run",
    runLeetcode: "/api/run-leetcode",
    fetch: "/api/fetch-leetcode",
    prepareSubmit: "/api/prepare-submit",
    submitAuto: "/api/submit-leetcode-auto",
    health: "/api/health",
  },
  mini: {
    run: "/mini-codex4lc/api/run",
    runLeetcode: "/mini-codex4lc/api/run-leetcode",
    fetch: "/mini-codex4lc/api/fetch-leetcode",
    prepareSubmit: "/mini-codex4lc/api/prepare-submit",
    submitAuto: "/mini-codex4lc/api/submit-leetcode-auto",
    health: "/mini-codex4lc/api/health",
  },
};

const NUMBER_KEYS = [
  "rag_top_k",
  "max_test_rounds",
  "timeout",
  "limit",
  "poll_interval",
  "max_polls",
  "max_steps",
  "max_tool_errors",
  "observation_window",
  "observation_preview_chars",
  "memory_top_k",
];

const BOOL_KEYS = [
  "llm_parallel",
  "disable_score_agent",
  "debug",
  "refresh",
  "wait",
  "enable_duel",
  "disable_memory",
];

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

  for (const key of NUMBER_KEYS) {
    if (payload[key] !== undefined) {
      payload[key] = Number(payload[key]);
    }
  }

  for (const key of BOOL_KEYS) {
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
    throw new Error(`响应不是 JSON，status=${response.status} body=${text.slice(0, 400)}`);
  }

  if (!response.ok || !json.ok) {
    const errType = json.error?.type || "HTTPError";
    const errMsg = json.error?.message || `status=${response.status}`;
    throw new Error(`${errType}: ${errMsg}`);
  }
  return json.data;
}

function updateSubmitOutputDir(value, runtime) {
  if (!value) {
    return;
  }
  submitOutputDirInput.value = value;
  const runtimeSelect = document.querySelector('#prepare-submit-form select[name="runtime"]');
  if (runtime && runtimeSelect) {
    runtimeSelect.value = runtime;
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

function renderBenchmarkSummary(data) {
  const comparison = data.comparison || {};
  benchmarkSummary.innerHTML = [
    '<div class="benchmark-cards">',
    `<article class="metric-card"><h4>Baseline</h4><p>本地：${comparison.baseline_local || "-"}</p><p>在线：${comparison.baseline_online || "-"}</p><p>耗时：${comparison.baseline_wall_clock_ms ?? "-"} ms</p><p>Tokens：${comparison.baseline_total_tokens ?? "-"}</p></article>`,
    `<article class="metric-card"><h4>Agent</h4><p>本地：${comparison.agent_local || "-"}</p><p>在线：${comparison.agent_online || "-"}</p><p>耗时：${comparison.agent_wall_clock_ms ?? "-"} ms</p><p>Tokens：${comparison.agent_total_tokens ?? "-"}</p></article>`,
    `<article class="metric-card"><h4>实验信息</h4><p>slug：${comparison.slug || "-"}</p><p>难度：${comparison.difficulty || "-"}</p><p>experiment_id：${data.experiment_id || "-"}</p><p>报告：${data.report_path || "-"}</p></article>`,
    "</div>",
  ].join("");
  benchmarkReportPreview.textContent = data.report_preview || "未生成报告内容。";
}

function renderBaselineSummary(data) {
  const baseline = data.baseline || {};
  const local = baseline.local_eval || {};
  const online = baseline.online_submission || {};
  const llm = baseline.llm_metrics || {};
  baselineSummary.innerHTML = [
    '<div class="benchmark-cards benchmark-cards-two">',
    `<article class="metric-card"><h4>Baseline 结果</h4><p>本地：${local.passed_tests ?? "-"}/${local.total_tests ?? "-"}</p><p>在线：${online.accepted ? "AC" : (online.status_msg || "-")}</p><p>耗时：${baseline.wall_clock_ms ?? "-"} ms</p><p>Tokens：${llm.total_tokens ?? "-"}</p></article>`,
    `<article class="metric-card"><h4>运行信息</h4><p>slug：${baseline.slug || "-"}</p><p>difficulty：${baseline.difficulty || "-"}</p><p>experiment_id：${data.experiment_id || "-"}</p><p>output_dir：${baseline.output_dir || "-"}</p></article>`,
    "</div>",
  ].join("");
  baselineDetailPreview.textContent = JSON.stringify(data, null, 2);
}

function setRuntimeFields(form, runtime) {
  const groups = form.querySelectorAll("[data-runtime]");
  groups.forEach((group) => {
    const shouldShow = group.dataset.runtime === runtime;
    group.hidden = !shouldShow;
    group.querySelectorAll("input, select, textarea, button").forEach((node) => {
      if (node.name && node.closest("[data-runtime]") === group) {
        node.disabled = !shouldShow;
      }
    });
  });
}

function bindRuntimeSelects() {
  document.querySelectorAll("form").forEach((form) => {
    const select = form.querySelector(".runtime-select");
    if (!select) {
      return;
    }
    const apply = () => setRuntimeFields(form, select.value);
    select.addEventListener("change", apply);
    apply();
  });
}

function applyPathPreset() {
  const path = window.location.pathname;
  const defaultRuntime = path.startsWith("/mini-codex4lc") ? "mini" : "multi";
  document.querySelectorAll('select[name="runtime"]').forEach((select) => {
    if (!path.startsWith("/benchmark")) {
      select.value = defaultRuntime;
    }
  });
  bindRuntimeSelects();

  if (path.startsWith("/benchmark")) {
    window.location.hash = "#benchmark";
  } else if (path.startsWith("/baseline")) {
    window.location.hash = "#baseline";
  } else if (path.startsWith("/mini-codex4lc")) {
    window.location.hash = "#run";
  } else if (path.startsWith("/leetcode-multi-agent")) {
    window.location.hash = "#run";
  }
}

async function submitRuntimeForm(form, title, endpointKey, onSuccess) {
  try {
    const payload = parseForm(form);
    const runtime = payload.runtime || "multi";
    const url = RUNTIME_API[runtime][endpointKey];
    printResult(`${title} (请求中)`, payload);
    const result = await requestJSON("POST", url, payload);
    printResult(`${title} (完成)`, result);
    if (onSuccess) {
      onSuccess(result, runtime);
    }
  } catch (err) {
    printError(err);
  }
}

document.getElementById("run-problem-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitRuntimeForm(event.currentTarget, "run-problem", "run", (result, runtime) => {
    updateSubmitOutputDir(result.output_dir, runtime);
  });
});

document.getElementById("run-leetcode-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitRuntimeForm(event.currentTarget, "run-leetcode", "runLeetcode", (result, runtime) => {
    updateSubmitOutputDir(result.summary?.output_dir || "", runtime);
  });
});

document.getElementById("fetch-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await submitRuntimeForm(event.currentTarget, "fetch-leetcode", "fetch");
});

const prepareSubmitForm = document.getElementById("prepare-submit-form");
prepareSubmitForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = parseForm(event.currentTarget);
    const runtime = payload.runtime || "multi";
    printResult("prepare-submit (请求中)", payload);
    const result = await requestJSON("POST", RUNTIME_API[runtime].prepareSubmit, payload);
    renderSubmissionPreview(result);
    submitAutoBtn.disabled = false;
    printResult("prepare-submit (完成)", {
      runtime,
      slug: result.slug,
      question_id: result.question_id,
      output_dir: payload.output_dir,
      submit_endpoint: result.submit_endpoint,
    });
  } catch (err) {
    printError(err);
  }
});

submitAutoBtn.addEventListener("click", async () => {
  try {
    const payload = parseForm(prepareSubmitForm);
    const runtime = payload.runtime || "multi";
    if (!payload.output_dir) {
      printError(new Error("请先填写 output_dir"));
      return;
    }
    printResult("submit-leetcode-auto (请求中)", payload);
    const result = await requestJSON("POST", RUNTIME_API[runtime].submitAuto, payload);
    if (result.prepared) {
      renderSubmissionPreview(result.prepared);
    }
    printResult("submit-leetcode-auto (完成)", result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("benchmark-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = parseForm(event.currentTarget);
    printResult("benchmark (请求中)", payload);
    const result = await requestJSON("POST", "/api/benchmark", payload);
    renderBenchmarkSummary(result);
    printResult("benchmark (完成)", result.comparison || result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("baseline-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const payload = parseForm(event.currentTarget);
    printResult("baseline (请求中)", payload);
    const result = await requestJSON("POST", "/api/baseline", payload);
    renderBaselineSummary(result);
    printResult("baseline (完成)", result.baseline || result);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-health").addEventListener("click", async () => {
  try {
    const [multiHealth, miniHealth] = await Promise.all([
      requestJSON("GET", RUNTIME_API.multi.health),
      requestJSON("GET", RUNTIME_API.mini.health),
    ]);
    printResult("health", { multi: multiHealth, mini: miniHealth });
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-runs").addEventListener("click", async () => {
  try {
    const payload = parseForm(document.getElementById("query-form"));
    const data = await requestJSON("GET", `/api/list-runs?limit=${payload.limit || 20}`);
    printResult("list-runs", data);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-trend").addEventListener("click", async () => {
  try {
    const payload = parseForm(document.getElementById("query-form"));
    const data = await requestJSON("GET", `/api/score-trend?limit=${payload.limit || 20}`);
    printResult("score-trend", data);
  } catch (err) {
    printError(err);
  }
});

document.getElementById("btn-clear").addEventListener("click", () => {
  output.textContent = "已清空。";
});

applyPathPreset();
