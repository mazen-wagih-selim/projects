# Down Syndrome Health RAG — Agent Context

**Event:** AI Hackathon 2026 (Aug 16–20, Zagazig, Egypt)  
**Team:** 4 engineers (no medical domain expertise)  
**Deliverable:** Medically grounded, evidence-traceable RAG system for Down Syndrome health Q&A  
**Deadline:** 5 days (Aug 20, 5 PM Egypt time)

---

## Core mission

Build a **Medical Q&A system** (Mode #3: safest, most citable) that answers factual health questions about Down Syndrome with citations, and refuses gracefully when evidence is insufficient.

**Non-negotiable principle:** Every answer must be traceable to an authoritative source. Hallucinations are failures.

---

## Use case

**User asks:** "What screening tests should a newborn with Down Syndrome have?"

**Good answer:**
```
Annual vision screening is recommended [AAP Pediatric Guidelines, 2022].
Hearing evaluations every 6 months until age 3, then annually [CDC Down Syndrome Care Checklist].
Thyroid function testing annually [GDSF Adult Guidelines].

Sources: AAP, CDC, GDSF
Confidence: high
```

**Bad answer:**
- Any fact without a source
- Making up screening schedules
- Refusing when evidence exists
- Conflating one guideline's recommendation with another's

---

## Scope boundaries

### In scope
- **What to do:** Screening schedules, care milestones, therapy recommendations, warning signs
- **How to answer it:** Structured data from authoritative PDFs, grounded in 5 trusted sources
- **User:** Parents, caregivers, health advocates seeking factual guidance

### Out of scope
- Diagnosis ("Does my child have Down Syndrome?")
- Treatment ("Can Down Syndrome be cured?") — outside evidence base
- Personal medical advice ("What should we do for our specific child?")
- Anything requiring real-time updates (e.g., medication recalls)

---

## Authoritative data sources

**All sources are free, public, citable:**

1. **AAP Pediatric Guidelines** (2022)  
   https://publications.aap.org/pediatrics/article/149/5/e2022057010/186778/

2. **GDSF Adult Care Guidelines** (2024)  
   https://www.dsacc.org/wp-content/uploads/2024/09/GLOBAL-Medical-Care-Guidelines-for-Adults-with-Down-Syndrome-2.pdf

3. **NDSS Healthcare Guidelines**  
   https://ndss.org/resources/healthcare-guidelines

4. **NIH Down Syndrome Consortium**  
   https://downsyndrome.nih.gov/resources

5. **CDC Data & Statistics**  
   https://www.cdc.gov/ncbddd/birthdefects/downsyndrome.html

**No** research papers, no social media, no forums. Guideline-only corpus.

---

## Architecture (7-stage pipeline)

```
1. Ingestion       → Extract text/tables from 5 PDFs
2. Chunking        → Split into semantic units (paragraphs, tables, sections)
3. Embeddings      → Vectorize chunks (BGE-base-en-v1.5, 768-dim)
4. Retrieval       → Semantic search (top 10 candidates per query)
5. Guardrails      → Filter irrelevant chunks (sim > 0.65, no meta/TOC)
6. Grounded LLM    → Generate answer with citations or refuse
7. Evidence panel  → Render citations + confidence to user
```

**All 7 stages are mandatory.** No shortcuts past stage 5 — guardrails prevent hallucinations.

---

## Quality gates (non-negotiable)

### Per-answer evaluation
- [ ] Every factual claim has a source attribution
- [ ] Source is from the 5 authoritative PDFs (not inferred, not from training)
- [ ] Confidence is labeled (high/moderate/low) based on evidence strength
- [ ] If best match < 0.65 similarity, answer refuses with "Insufficient reliable information"

### System evaluation (10–15 test Q&A pairs)
- [ ] Retrieval recall: top 3 chunks actually answer the query (>70% accuracy)
- [ ] Citation accuracy: every cited source appears in the actual PDF (100%)
- [ ] Refusal appropriateness: model refuses when evidence is insufficient (>80% precision)
- [ ] No hallucinations: zero invented facts or fabricated sources

---

## System prompt (stage 6)

```
You are a Down Syndrome health advisor. Your role is to answer factual health questions 
using ONLY the provided sources. Never infer, guess, or use outside knowledge.

Rules:
1. CITE or REFUSE. Every claim must cite a source or you must say "I don't have 
   reliable information on this topic."
2. Format your response as JSON:
   {
     "answer": "...",
     "sources": [
       {
         "title": "AAP Pediatric Guidelines",
         "year": 2022,
         "confidence": "high|moderate|low"
       }
     ],
     "can_answer": true/false
   }
3. If can_answer is false, explain why in the answer field: 
   "The provided guidelines do not cover [topic]."
4. Confidence levels:
   - high: claim appears in 2+ sources or is explicitly stated in source
   - moderate: claim appears in 1 source with clear support
   - low: claim is implied or tangential to the source material
```

---

## Development priorities (48–72 hours)

### Day 1 (hours 0–24): Guardrails
- [ ] Implement relevance filter (cosine sim > 0.65)
- [ ] Reject metadata/TOC/index chunks
- [ ] Test on 5 sample queries

### Day 2 (hours 24–48): Citation layer
- [ ] Wire system prompt (cite or refuse)
- [ ] JSON output parsing
- [ ] Test refusal on out-of-scope queries

### Day 3 (hours 48–72): Evidence UI
- [ ] Render citations + confidence badges
- [ ] Full end-to-end test (query → answer → evidence)
- [ ] Benchmark on 10–15 realistic Q&A pairs

### By demo (Aug 20): Checkpoint
- [ ] Every answer has a cite or a graceful refusal
- [ ] No hallucinations on test set
- [ ] Live demo ready

---

## What success looks like

**Live demo (5 min):**
1. User asks: "What annual health screenings should a child with Down Syndrome have?"
2. System retrieves relevant chunks from AAP + CDC guidelines
3. System generates answer with inline citations [AAP 2022], [CDC]
4. Evidence panel shows sources and confidence levels
5. User clicks a citation → opens the original PDF section

**No hand-waving, no LLM magic tricks — evidence trail is visible.**

---

## Decision record: Why Down Syndrome?

- **Narrow domain** → Easier to define scope than rare disease genetics
- **Massive free databases** → 5 authoritative, current guidelines (vs. 0 for niche topics)
- **Non-proprietary** → No licensing issues, students can fork the project
- **Hackathon-scoped** → All data sourcing + chunking + baseline retrieval doable in 72h
- **Real impact** → Helps parents and caregivers find reliable health info

---

## Red flags (stop and replan if you hit these)

🚩 **Retrieval can't find relevant chunks for 30%+ of test queries**  
→ Chunking is too coarse OR similarity threshold is too high  
→ Try re-chunking (smaller unit size) or lower threshold (0.60)

🚩 **LLM is citing sources that don't exist in the PDFs**  
→ Hallucination at stage 6  
→ Enforce retrieval context strictly; add citation validation layer

🚩 **Confidence scoring doesn't match actual evidence quality**  
→ System prompt isn't guiding confidence correctly  
→ Re-calibrate prompt with explicit examples

🚩 **Users can't verify answers (citations are vague)**  
→ Evidence panel isn't showing enough detail  
→ Add: source title + year + exact page reference

---

## Vocabulary (use consistently)

- **Grounding** = tracing answer to source (not hallucinating)
- **Citation** = reference back to original PDF
- **Confidence** = assessment of how strongly evidence supports the claim
- **Refusal** = graceful "I don't know" when evidence is insufficient
- **Hallucination** = LLM inventing facts or sources (failure mode)
- **Guardrail** = automated filter to prevent bad data reaching the LLM

---

## Checkpoints (save progress here)

- [ ] **Day 1 EOD:** 5 PDFs downloaded, Stage 1–4 pipeline working, retrieval tested
- [ ] **Day 2 EOD:** Stage 5–6 implemented, guardrails filtering noise, test refusals working
- [ ] **Day 3 EOD:** Stage 7 UI live, full pipeline E2E tested, 10 Q&A pairs benchmarked
- [ ] **Day 4:** Demo prep, hypothesis documentation, edge cases documented
- [ ] **Aug 20 5 PM:** Live demo, code pushed, presentation ready

---

## Final note

This system's credibility lives entirely in its grounding. You can't fake citations or confidence. Every answer the user sees will be scrutinized — good news is, you have the evidence right there in the PDFs to back it up.

Build defensively. When in doubt, refuse. A "I don't know" is always better than a confident hallucination.

**You've got this. 🚀**
