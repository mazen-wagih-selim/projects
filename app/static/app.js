const embeddingModel = document.getElementById("embeddingModel");
const embeddingNote = document.getElementById("embeddingNote");
const chunkMethod = document.getElementById("chunkMethod");
const chunkNote = document.getElementById("chunkNote");
const chunkSize = document.getElementById("chunkSize");
const chunkSizeValue = document.getElementById("chunkSizeValue");
const chunkOverlap = document.getElementById("chunkOverlap");
const chunkOverlapValue = document.getElementById("chunkOverlapValue");
const kChunks = document.getElementById("kChunks");
const kValue = document.getElementById("kValue");
const processBtn = document.getElementById("processBtn");
const progressWrap = document.getElementById("progressWrap");
const progressFill = document.getElementById("progressFill");
const progressText = document.getElementById("progressText");
const indexMeta = document.getElementById("indexMeta");
const indexBadge = document.getElementById("indexBadge");
const queryForm = document.getElementById("queryForm");
const queryInput = document.getElementById("queryInput");
const findBtn = document.getElementById("findBtn");
const queryError = document.getElementById("queryError");
const emptyState = document.getElementById("emptyState");
const metrics = document.getElementById("metrics");
const metricCount = document.getElementById("metricCount");
const metricTop = document.getElementById("metricTop");
const metricAvg = document.getElementById("metricAvg");
const chunkList = document.getElementById("chunkList");

let methodMeta = {};
let modelMeta = {};

function setProgress(percent, message) {
  progressWrap.classList.remove("hidden");
  progressFill.style.width = `${percent}%`;
  progressText.textContent = message;
}

function formatScore(value) {
  return Number(value).toFixed(4);
}

function currentParams() {
  return {
    embedding_model: embeddingModel.value,
    chunk_method: chunkMethod.value,
    chunk_size: Number(chunkSize.value),
    chunk_overlap: Number(chunkOverlap.value),
    k: Number(kChunks.value),
  };
}

function renderIndex(index) {
  if (!index) {
    indexBadge.textContent = "No index";
    indexBadge.classList.remove("ready");
    findBtn.disabled = true;
    indexMeta.textContent = "Chroma is empty. Hit Process to ingest the PDFs.";
    return;
  }
  indexBadge.textContent = `${index.num_chunks} chunks indexed`;
  indexBadge.classList.add("ready");
  findBtn.disabled = false;
  indexMeta.innerHTML = [
    `<div><strong>${index.num_pdfs}</strong> PDFs · <strong>${index.num_pages}</strong> pages · <strong>${index.num_chunks}</strong> chunks</div>`,
    `<div>Model: ${index.embedding_model}</div>`,
    `<div>Chunks: ${index.chunk_method} · size ${index.chunk_size} · overlap ${index.chunk_overlap}</div>`,
    `<div>Files: ${(index.sources || []).join(", ")}</div>`,
  ].join("");
}

function renderResults(data) {
  emptyState.classList.add("hidden");
  metrics.classList.remove("hidden");
  metricCount.textContent = data.retrieved_count;
  metricTop.textContent = formatScore(data.top_similarity);
  metricAvg.textContent = formatScore(data.average_similarity);
  chunkList.innerHTML = data.chunks
    .map(
      (chunk) => `
      <article class="chunk">
        <div class="chunk-head">
          <span class="citation">${chunk.citation || chunk.filename || "source"} · chunk ${chunk.chunk_index}</span>
          <span class="score">${formatScore(chunk.similarity)}</span>
        </div>
        <p>${escapeHtml(chunk.text)}</p>
      </article>`
    )
    .join("");
}

function escapeHtml(text) {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function syncNotes() {
  embeddingNote.textContent = modelMeta[embeddingModel.value]?.note || "";
  chunkNote.textContent = methodMeta[chunkMethod.value]?.description || "";
  chunkSizeValue.textContent = chunkSize.value;
  chunkOverlapValue.textContent = chunkOverlap.value;
  kValue.textContent = kChunks.value;
}

async function loadOptions() {
  const options = await fetch("/api/options").then((r) => r.json());
  const groups = {};
  options.embedding_models.forEach((model) => {
    modelMeta[model.id] = model;
    if (!groups[model.group]) {
      const optgroup = document.createElement("optgroup");
      optgroup.label = model.group;
      groups[model.group] = optgroup;
      embeddingModel.appendChild(optgroup);
    }
    const option = document.createElement("option");
    option.value = model.id;
    option.textContent = `${model.label} — ${model.note}`;
    groups[model.group].appendChild(option);
  });
  options.chunk_methods.forEach((method) => {
    methodMeta[method.id] = method;
    const option = document.createElement("option");
    option.value = method.id;
    option.textContent = method.label;
    chunkMethod.appendChild(option);
  });
  chunkSize.min = options.chunk_size.min;
  chunkSize.max = options.chunk_size.max;
  chunkSize.value = options.chunk_size.default;
  chunkOverlap.min = options.chunk_overlap.min;
  chunkOverlap.max = options.chunk_overlap.max;
  chunkOverlap.value = options.chunk_overlap.default;
  kChunks.min = options.k.min;
  kChunks.max = options.k.max;
  kChunks.value = options.k.default;
  embeddingModel.value = options.defaults.embedding_model;
  chunkMethod.value = options.defaults.chunk_method;
  syncNotes();
}

async function loadStatus() {
  const status = await fetch("/api/status").then((r) => r.json());
  renderIndex(status.ready ? status.index : null);
}

async function processCorpus() {
  const params = currentParams();
  if (params.chunk_overlap >= params.chunk_size) {
    setProgress(0, "Overlap must be smaller than chunk size.");
    return;
  }
  processBtn.disabled = true;
  findBtn.disabled = true;
  setProgress(1, "Starting ingestion…");
  try {
    const response = await fetch("/api/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop();
      for (const part of parts) {
        const line = part.split("\n").find((item) => item.startsWith("data: "));
        if (!line) continue;
        const event = JSON.parse(line.slice(6));
        if (event.stage === "error") {
          setProgress(0, event.message);
          await loadStatus();
          return;
        }
        setProgress(event.percent || 0, event.message || "Working…");
        if (event.stage === "complete") {
          renderIndex(event.result);
          emptyState.textContent = "Index updated. Enter a query and hit Find.";
          emptyState.classList.remove("hidden");
          metrics.classList.add("hidden");
          chunkList.innerHTML = "";
        }
      }
    }
  } catch (error) {
    setProgress(0, error.message || "Ingestion failed");
  } finally {
    processBtn.disabled = false;
    await loadStatus();
  }
}

queryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  queryError.classList.add("hidden");
  findBtn.disabled = true;
  try {
    const response = await fetch("/api/retrieve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: queryInput.value, k: Number(kChunks.value) }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Retrieval failed");
    }
    renderResults(data);
  } catch (error) {
    queryError.textContent = error.message;
    queryError.classList.remove("hidden");
  } finally {
    findBtn.disabled = false;
  }
});

[embeddingModel, chunkMethod, chunkSize, chunkOverlap, kChunks].forEach((el) => {
  el.addEventListener("input", syncNotes);
});
processBtn.addEventListener("click", processCorpus);

loadOptions().then(loadStatus);
