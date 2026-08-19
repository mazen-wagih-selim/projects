# Down Syndrome Support Assistant

This project is a grounded retrieval-augmented generation (RAG) assistant for Down Syndrome health information. It has two related interfaces:

1. **Retrieval Lab**: ingest PDFs, inspect the Chroma index, and search retrieved evidence.
2. **Support Agent**: route caregiver questions into a case-specific workflow, retrieve evidence, and generate a structured response through Gemini.

The assistant is informational and does not diagnose, replace a clinician, or provide emergency care.

## Quick Start

### Install

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Put source PDF files in `data/`. The ingestion process reads every `*.pdf` file in that directory.

### Configure the agent

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_key
```

The default chat model is `gemini-2.5-flash`. OpenAI embedding models additionally require:

```env
OPENAI_API_KEY=your_openai_key
```

Local Hugging Face embedding models download on first use. They run on CUDA when available and otherwise on CPU.

### Start the Retrieval Lab

```bash
python run.py
```

Open `http://127.0.0.1:8000`. Use **Process** to build an index, then **Find** to search it.

### Start the Support Agent

```bash
python run_agent_pipeline.py
```

Open `http://127.0.0.1:8001/agent`. The agent uses the index created by the Retrieval Lab, so run **Process** first if no index exists.

## System Flow

### 1. Ingestion

The ingestion pipeline in `src/pipeline.py`:

1. Finds all PDFs under `data/`.
2. Loads each page with LangChain `PyMuPDFLoader`.
3. Adds filename, page number, page label, and source metadata.
4. Splits pages using the selected chunking strategy.
5. Embeds chunks in batches of 32.
6. Creates a new persisted Chroma index using cosine distance.
7. Saves index parameters and source information to `chroma/index_meta.json`.
8. Removes older timestamped indexes after the new index is ready.

The active index is stored under `chroma/indexes/<timestamp>/`.

### 2. Retrieval

For a query, the pipeline loads the active index and requests the top `k` candidates. The default is `k=5`.

Chroma returns cosine distances. The application converts each distance to a displayed similarity score:

```text
similarity = clamp(1 - cosine_distance, 0, 1)
```

The current evidence filter is query-relative:

```text
threshold = max(0.55, best_candidate_similarity - 0.10)
```

Only chunks with `similarity >= threshold` are kept. Therefore, `k` is the maximum number of candidates retrieved, not necessarily the number passed to the LLM. The retrieval response reports:

- `k`: requested candidate count
- `similarity_threshold`: threshold used for this query
- `retrieved_count`: chunks remaining after filtering
- `top_similarity`: best retained similarity
- `average_similarity`: average retained similarity
- `chunks`: the evidence passed to the agent prompt

The implementation is in `src/retrieval.py`; the constants are `MIN_SIMILARITY_THRESHOLD = 0.55` and `RELATIVE_SIMILARITY_MARGIN = 0.10`.

### 3. Agent routing

Each chat request is first sent to the router model with the user message and patient profile. The router must return JSON selecting exactly one case:

| Case | Name | Purpose |
| --- | --- | --- |
| `case_1` | Medical question | Factual questions, symptoms, screening, risks, and diagnoses |
| `case_2` | Activity recommendation | Activities, exercise, therapy, routines, nutrition, and caregiver support |
| `case_3` | Health alert | Overdue screenings, missing follow-ups, or profile-triggered risks |
| `case_4` | Specialist referral | Situations needing a neurologist, psychologist, or other specialist |

If the router request fails or returns invalid JSON, `classify_case` uses keyword and profile-based fallback rules. Profile alerts and overdue screening signals take priority over ordinary question classification.

### 4. Grounded answer generation

After routing, the agent:

1. Retrieves evidence for the original user query.
2. Builds a prompt containing the user query, patient profile, recent conversation history, selected case, and filtered evidence chunks.
3. Sends the case-specific system prompt and user prompt together in one Gemini request.
4. Parses the model response as JSON.
5. Stores the user message and assistant result in the in-memory session.

The case prompts require the model to use only the supplied evidence, avoid unsupported medical claims, use cautious caregiver-friendly language, and return a case-specific JSON schema. If the model call fails, each case has a conservative fallback response.

The router call does not receive retrieval chunks. The case-response call receives the filtered chunks.

### 5. Health alerts

`evaluate_health_alerts` performs deterministic profile checks independently of the LLM. It can report:

- Overdue cardiac screening
- Thyroid screening due after 12 months
- Overdue hearing testing
- Sudden behavior or symptom patterns requiring medical evaluation
- Memory or cognitive change in an adult patient
- A milestone-based screening follow-up marked overdue

Each alert includes a code, title, message, and severity (`watch` or `urgent`).

### 6. Session memory

`AgentMemoryStore` keeps sessions in process memory. Each session contains:

- `session_id`
- Conversation history with timestamps
- Patient profile fields

The answer prompt includes the most recent eight history entries. Sessions disappear when the server restarts; there is currently no database or authentication layer.

## HTTP APIs

### Retrieval Lab: `http://127.0.0.1:8000`

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/` | Retrieval UI |
| `GET` | `/api/options` | Available models, chunk methods, ranges, and defaults |
| `GET` | `/api/status` | Active index status and metadata |
| `POST` | `/api/ingest` | Stream index-building progress as Server-Sent Events |
| `POST` | `/api/retrieve` | Retrieve and filter evidence chunks |

Example retrieval request:

```json
{
	"query": "What screening tests are recommended?",
	"k": 5
}
```

### Support Agent: `http://127.0.0.1:8001`

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/agent` | Support Agent UI |
| `GET` | `/agent/api/health` | Service health and model name |
| `POST` | `/agent/api/chat` | Route, retrieve, and generate a case response |
| `POST` | `/agent/api/alerts` | Run deterministic profile and milestone checks |
| `GET` | `/agent/api/session/{session_id}` | Inspect in-memory session state |

Example chat request:

```json
{
	"message": "What activities can support speech development?",
	"session_id": "caregiver-001",
	"patient_profile": {
		"age_years": 7,
		"down_syndrome_type": "standard trisomy 21"
	},
	"k": 5
}
```

The chat response includes the selected `case`, human-readable `case_label`, structured `result`, and complete `retrieval` diagnostics.

## Configuration

The Retrieval Lab exposes these defaults in `src/config.py`:

| Parameter | Default | Allowed values |
| --- | --- | --- |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` | Hugging Face, OpenAI, and multilingual models listed in `/api/options` |
| Chunk method | `recursive` | `recursive`, `character`, `token`, `sentence`, `markdown` |
| Chunk size | `800` | `100` to `3000` |
| Chunk overlap | `80` | `50` to `100`, and less than chunk size |
| Candidate `k` | `5` | `1` to `20` in the Retrieval Lab; `1` to `10` in the agent API |

The agent retrieval default is also `k=5`. The adaptive evidence filter is configured in `src/retrieval.py`.

## Project Layout

```text
app/
	main.py             Retrieval Lab FastAPI app
	agent_app.py        Support Agent FastAPI app
	static/              Retrieval Lab UI
	agent_static/        Support Agent UI
src/
	agent_runtime.py     Sessions, routing, prompts, responses, and alerts
	agent_prompts.py     Router and case-specific system prompts
	pipeline.py          Ingestion and retrieval orchestration
	loaders.py           PDF loading and source metadata
	chunking.py          Configurable document splitting
	embeddings.py        Hugging Face/OpenAI embedding factory and cache
	vectorstore.py       Chroma creation, persistence, and metadata
	retrieval.py         Similarity scoring and adaptive filtering
	config.py             Pipeline defaults and validation
data/                   Source PDFs
chroma/                 Active and historical persisted indexes
docs/                   Project notes and source material
notebooks/              Day 1-4 development notebooks
tests/                  Python tests
run.py                  Retrieval Lab launcher
run_agent_pipeline.py   Support Agent launcher
```

## Development Checks

Compile the retrieval module:

```bash
python -m py_compile src/retrieval.py
```

Run the current tests:

```bash
python -m unittest discover -s tests
```

## Current Limitations

- The router and answer generation require `GEMINI_API_KEY`.
- The answer model is instructed to stay grounded, but model output is not independently fact-checked.
- Session memory is process-local and lost on restart.
- Retrieval thresholds are heuristic and should be calibrated against labeled query/chunk examples for production use.
- The simple fallback classifier uses keyword matching when the router call fails.
- There is no authentication, authorization, rate limiting, or persistent patient-data store.
# mazen-wagih-selim-projects
# mazen-wagih-selim-projects
# mazen-wagih-selim-projects
# projects
