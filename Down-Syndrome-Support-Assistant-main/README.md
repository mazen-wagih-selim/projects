# Retrieval Lab

Parameterized RAG retrieval template: ingest PDFs, chunk them, embed, write Chroma, then query from a small web UI.

## What it does

1. Reads every PDF in `data/`
2. Parses pages with LangChain `PyMuPDFLoader`
3. Chunks text with the method you choose
4. Attaches citation metadata (`filename`, page, `chunk_id`)
5. Builds embeddings
6. Rebuilds a persisted Chroma index in `chroma/`
7. Retrieves top-k chunks with similarity scores

## Setup

```bash
git clone https://github.com/ahmed4mohamed4/Down-Syndrome-Support-Assistant.git
```

```bash
cd Down-Syndrome-Support-Assistant
```

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

## Local Hugging Face models download on first use. OpenAI models need `OPENAI_API_KEY`.

## UI parameters

| Control | Range / options |
| --- | --- |
| Embedding model | MiniLM, MPNet, BGE, GTE, E5, multilingual, OpenAI |
| Chunk methodology | recursive, character, token, sentence, markdown |
| Chunk size | 100–3000 |
| Chunk overlap | 50–100 |
| k chunks | 1–20 |

**Process** rebuilds Chroma. **Find** searches the current index.

## Project layout

```
app/            FastAPI + HTML/CSS/JS UI
src/            ingest, chunk, embed, chroma, retrieve
data/           source PDFs
chroma/         persisted Chroma files (created after Process)
```
