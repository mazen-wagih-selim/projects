"""Run a reproducible sample of the Down Syndrome RAG test suite."""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent_runtime import AgentPipeline, evaluate_health_alerts

QUESTIONS_PATH = ROOT / "questions_to_use.md"
LOG_PATH = Path(__file__).resolve().parent / "rag_test_log.json"
DEFAULT_SAMPLE_SIZE = 12
DEFAULT_K = 5

PROFILES: tuple[dict[str, Any], ...] = (
    {"profile_id": "newborn", "age_days": 10, "age_months": 0, "age_years": 0, "down_syndrome_type": "trisomy 21"},
    {"profile_id": "infant", "age_months": 6, "age_years": 0.5, "down_syndrome_type": "mosaic"},
    {"profile_id": "child", "age_months": 36, "age_years": 3, "down_syndrome_type": "translocation"},
    {"profile_id": "teenager", "age_years": 14, "down_syndrome_type": "trisomy 21"},
    {"profile_id": "adult", "age_years": 42, "adult_age": True, "down_syndrome_type": "trisomy 21"},
)

PROFILE_OVERRIDES: dict[str, dict[str, Any]] = {
    "Q21": {"age_months": 14, "age_years": 14 / 12, "thyroid_status": "missing"},
    "Q22": {"age_years": 35, "adult_age": True, "diabetes_screening_status": "overdue"},
    "Q23": {"age_years": 3, "hearing_test_status": "overdue"},
    "Q25": {"age_years": 10, "symptom_cluster": "neck pain"},
    "Q26": {"age_years": 42, "adult_age": True, "memory_decline": True},
    "Q28": {"age_years": 3, "cardiac_screening_status": "overdue"},
    "Q29": {"age_days": 10, "age_months": 0, "age_years": 0, "thyroid_status": "missing"},
    "Q30": {"age_years": 42, "adult_age": True, "symptom_cluster": "rapid weight loss"},
    "Q31": {"age_years": 8, "sudden_behavior_change": True},
}


def parse_questions(markdown: str) -> list[dict[str, str]]:
    current_case = "case_1"
    questions: list[dict[str, str]] = []
    lines = markdown.splitlines()
    for index, line in enumerate(lines):
        heading = re.match(r"## Case (\d+):", line)
        if heading:
            current_case = f"case_{heading.group(1)}"
            continue
        match = re.match(r"\*\*(Q\d+)\*\*", line)
        if not match:
            continue
        question = ""
        for candidate in lines[index + 1 :]:
            candidate = candidate.strip()
            if candidate and not candidate.startswith(">"):
                question = candidate
                break
        if question:
            questions.append({"question_id": match.group(1), "question": question, "expected_case": current_case})
    if len(questions) < 10:
        raise ValueError(f"Expected at least 10 questions in {QUESTIONS_PATH}, found {len(questions)}.")
    return questions


def choose_questions(questions: list[dict[str, str]], sample_size: int, seed: int) -> list[dict[str, str]]:
    if sample_size < 10:
        raise ValueError("sample_size must be at least 10")
    if sample_size > len(questions):
        raise ValueError(f"sample_size cannot exceed the {len(questions)} available questions")
    randomizer = random.Random(seed)
    selected: list[dict[str, str]] = []
    for case in ("case_1", "case_2", "case_3", "case_4"):
        candidates = [item for item in questions if item["expected_case"] == case]
        selected.append(randomizer.choice(candidates))
    remaining = [item for item in questions if item not in selected]
    selected.extend(randomizer.sample(remaining, sample_size - len(selected)))
    randomizer.shuffle(selected)
    return selected


def profile_for(question_id: str, position: int) -> dict[str, Any]:
    profile = dict(PROFILES[position % len(PROFILES)])
    profile.update(PROFILE_OVERRIDES.get(question_id, {}))
    return profile


def flags_from(result: dict[str, Any], profile: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
    alerts = evaluate_health_alerts(profile, {})
    raw_result_flags = result.get("flags") or result.get("alerts") or []
    if isinstance(raw_result_flags, list):
        alerts.extend(item for item in raw_result_flags if isinstance(item, dict))
    unique_alerts: list[dict[str, Any]] = []
    seen: set[str] = set()
    for alert in alerts:
        code = str(alert.get("code") or alert.get("type") or alert.get("title") or "UNSPECIFIED_FLAG")
        if code not in seen:
            unique_alerts.append(alert)
            seen.add(code)
    return sorted(seen), unique_alerts


def evaluate(sample_size: int = DEFAULT_SAMPLE_SIZE, seed: int = 20260819, k: int = DEFAULT_K) -> dict[str, Any]:
    questions = parse_questions(QUESTIONS_PATH.read_text(encoding="utf-8"))
    selected = choose_questions(questions, sample_size, seed)
    pipeline = AgentPipeline()
    results: list[dict[str, Any]] = []

    for position, item in enumerate(selected):
        profile = profile_for(item["question_id"], position)
        try:
            response = pipeline.handle_message(
                item["question"],
                session_id=f"evaluation-{position}",
                profile=profile,
                k=k,
            )
            answer_result = response.get("result") or {}
            retrieval = response.get("retrieval") or {}
            flags, alert_details = flags_from(answer_result, profile)
            chunks = retrieval.get("chunks") or []
            results.append({
                "question_id": item["question_id"],
                "question": item["question"],
                "answer": answer_result.get("answer", ""),
                "confidence": answer_result.get("confidence", "unknown"),
                "chunks_used": [
                    {
                        "chunk_id": chunk.get("chunk_id"),
                        "filename": chunk.get("filename"),
                        "page_label": chunk.get("page_label"),
                        "similarity": chunk.get("similarity"),
                    }
                    for chunk in chunks
                ],
                "chunk_similarities": [chunk.get("similarity") for chunk in chunks],
                "flags_found": flags,
                "flag_details": alert_details,
                "case_detected": response.get("case"),
                "expected_case": item["expected_case"],
                "profile": profile,
                "retrieval": {
                    "retrieved_count": retrieval.get("retrieved_count", 0),
                    "top_similarity": retrieval.get("top_similarity", 0.0),
                    "average_similarity": retrieval.get("average_similarity", 0.0),
                },
            })
        except Exception as exc:
            results.append({
                "question_id": item["question_id"],
                "question": item["question"],
                "answer": "",
                "confidence": "error",
                "chunks_used": [],
                "chunk_similarities": [],
                "flags_found": [],
                "flag_details": [],
                "case_detected": None,
                "expected_case": item["expected_case"],
                "profile": profile,
                "error": f"{type(exc).__name__}: {exc}",
            })

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "sample_size": sample_size,
        "k": k,
        "question_source": str(QUESTIONS_PATH),
        "results": results,
    }


def write_log(payload: dict[str, Any], path: Path = LOG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        json.dump(payload, temporary, indent=2, ensure_ascii=False)
        temporary.write("\n")
        temporary_path = Path(temporary.name)
    temporary_path.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--seed", type=int, default=20260819)
    parser.add_argument("--k", type=int, default=DEFAULT_K)
    parser.add_argument("--output", type=Path, default=LOG_PATH)
    args = parser.parse_args()
    payload = evaluate(args.sample_size, args.seed, args.k)
    write_log(payload, args.output)
    print(f"Wrote {len(payload['results'])} results to {args.output}")


if __name__ == "__main__":
    main()