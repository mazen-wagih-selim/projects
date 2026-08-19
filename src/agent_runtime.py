"""Router + case-handling runtime for the Down Syndrome agent pipeline."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from src.agent_prompts import CASE_PROMPTS, MAIN_ROUTER_SYSTEM_PROMPT, UNIFIED_AGENT_SYSTEM_PROMPT
from src.pipeline import RAGPipeline

DEFAULT_MODEL = "gemini-3.6-flash"


class CaseType(str, Enum):
    MEDICAL_QUESTION = "case_1"
    ACTIVITY_RECOMMENDATION = "case_2"
    HEALTH_ALERT = "case_3"
    SPECIALIST_REFERRAL = "case_4"


@dataclass
class AgentSession:
    session_id: str
    history: list[dict[str, Any]] = field(default_factory=list)
    profile: dict[str, Any] = field(default_factory=dict)

    def add_message(self, role: str, content: str, **metadata: Any) -> None:
        self.history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            **metadata,
        })


class AgentMemoryStore:
    def __init__(self) -> None:
        self.sessions: dict[str, AgentSession] = {}

    def get_or_create(self, session_id: str, profile: dict[str, Any] | None = None) -> AgentSession:
        if session_id not in self.sessions:
            self.sessions[session_id] = AgentSession(session_id=session_id, profile=profile or {})
        elif profile:
            self.sessions[session_id].profile.update(profile)
        return self.sessions[session_id]


def _clean_json_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    return text.strip()


def _parse_json_response(raw: str) -> dict[str, Any]:
    cleaned = _clean_json_text(raw)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            candidate = cleaned[start : end + 1]
            return json.loads(candidate)
        raise ValueError("Model response was not valid JSON.")


def _gemini_request(system_prompt: str, user_prompt: str, model: str = DEFAULT_MODEL) -> str:
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is not set. Add it to the .env file.")

    try:
        from google import genai

        client = genai.Client()
        response = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config={
                "system_instruction": system_prompt,
                "temperature": 0.2,
                "top_p": 0.9,
            },
        )
    except ImportError as exc:
        raise RuntimeError("The google-genai package is not installed.") from exc
    except Exception as exc:
        raise RuntimeError(f"Gemini API error: {exc}") from exc

    text = response.text or ""
    if not text:
        raise RuntimeError("Gemini returned an empty response.")
    return text


def classify_case(user_input: str, profile: dict[str, Any] | None = None) -> CaseType:
    text = (user_input or "").strip().lower()
    if not text:
        return CaseType.MEDICAL_QUESTION

    profile = profile or {}
    proactive_alert = bool(profile.get("cardiac_screening_status") == "overdue") or bool(
        profile.get("is_overdue_screening")
    )
    urgent_symptoms = any(
        token in text
        for token in [
            "neurologist",
            "neurosurgeon",
            "psychologist",
            "specialist",
            "emergency",
            "neck pain",
            "sudden behavior change",
            "memory decline",
            "trouble walking",
            "refusal to walk",
        ]
    )
    if proactive_alert or "overdue" in text or "screening is overdue" in text:
        return CaseType.HEALTH_ALERT
    if urgent_symptoms:
        return CaseType.SPECIALIST_REFERRAL
    if any(
        token in text
        for token in [
            "exercise",
            "therapy",
            "speech",
            "physical therapy",
            "routine",
            "nutrition",
            "diet",
            "daily habits",
            "feeding",
            "toilet",
            "activity",
            "habits",
            "home activities",
        ]
    ):
        return CaseType.ACTIVITY_RECOMMENDATION
    if any(token in text for token in ["what is", "symptom", "screening", "test", "diagnose", "risk", "thyroid", "heart defect", "sleep apnea", "cardiac", "hearing", "vision"]):
        return CaseType.MEDICAL_QUESTION
    if any(token in text for token in ["specialist", "doctor", "neurologist", "neurosurgeon", "psychologist"]):
        return CaseType.SPECIALIST_REFERRAL
    return CaseType.MEDICAL_QUESTION


def route_query_with_llm(user_input: str, profile: dict[str, Any] | None = None) -> CaseType:
    try:
        response = _gemini_request(
            MAIN_ROUTER_SYSTEM_PROMPT,
            json.dumps({"user_input": user_input, "profile": profile or {}}, ensure_ascii=False),
        )
        payload = _parse_json_response(response)
        case = payload.get("case")
        if case in {item.value for item in CaseType}:
            return CaseType(case)
    except Exception:
        pass
    return classify_case(user_input, profile)


def build_evidence_context(retrieved: dict[str, Any]) -> str:
    chunks = retrieved.get("chunks", [])
    if not chunks:
        return "No evidence chunks were retrieved."

    blocks = []
    for chunk in chunks:
        filename = chunk.get("filename") or "unknown"
        page = chunk.get("page_label") or "n/a"
        similarity = chunk.get("similarity", 0.0)
        text = chunk.get("text", "").strip().replace("\n", " ")
        blocks.append(
            f"[Source: {filename} | page: {page} | similarity: {similarity}]\n{text}"
        )
    return "\n\n".join(blocks)


def build_case_prompt(case: CaseType, query: str, profile: dict[str, Any], history: list[dict[str, Any]], retrieved: dict[str, Any]) -> tuple[str, str]:
    system_prompt = CASE_PROMPTS[case.value]
    context = build_evidence_context(retrieved)
    memory = json.dumps(history[-8:], ensure_ascii=False)
    user_prompt = json.dumps(
        {
            "user_query": query,
            "patient_profile": profile,
            "conversation_history": memory,
            "evidence_context": context,
            "routing_case": case.value,
        },
        ensure_ascii=False,
    )
    return system_prompt, user_prompt


def build_unified_prompt(query: str, profile: dict[str, Any], history: list[dict[str, Any]], retrieved: dict[str, Any]) -> tuple[str, str]:
    context = build_evidence_context(retrieved)
    memory = json.dumps(history[-8:], ensure_ascii=False)
    user_prompt = json.dumps(
        {
            "user_query": query,
            "patient_profile": profile,
            "conversation_history": memory,
            "evidence_context": context,
        },
        ensure_ascii=False,
    )
    return UNIFIED_AGENT_SYSTEM_PROMPT, user_prompt


def _fallback_result(retrieved: dict[str, Any]) -> dict[str, Any]:
    """Return useful, strictly extractive evidence when generation is unavailable."""
    chunks = retrieved.get("chunks", [])
    sources = []
    excerpts = []
    seen_sources = set()
    for chunk in chunks[:3]:
        filename = chunk.get("filename") or "Guideline source"
        page = chunk.get("page_label") or "n/a"
        source_key = (filename, page)
        if source_key not in seen_sources:
            sources.append({
                "title": filename,
                "year": chunk.get("metadata", {}).get("year", "n/a"),
                "page": page,
                "confidence": "moderate" if chunk.get("similarity", 0) >= 0.65 else "low",
            })
            seen_sources.add(source_key)
        text = " ".join((chunk.get("text") or "").split())
        if text:
            excerpts.append(f"[{filename}, page {page}] {text[:700]}")

    if not excerpts:
        return {
            "answer": "I don't have reliable information on this topic.",
            "sources": [],
            "can_answer": False,
            "confidence": "low",
            "generation_status": "fallback_no_evidence",
        }

    return {
        "answer": (
            "The answer service is temporarily unavailable. The following relevant "
            "guideline excerpts were retrieved; please review them with a clinician:\n\n"
            + "\n\n".join(excerpts)
        ),
        "sources": sources,
        "can_answer": True,
        "confidence": "moderate",
        "generation_status": "fallback_extracts",
    }


def _fallback_response_for_case(case: CaseType, retrieved: dict[str, Any]) -> dict[str, Any]:
    if case in {CaseType.MEDICAL_QUESTION, CaseType.ACTIVITY_RECOMMENDATION}:
        return _fallback_result(retrieved)
    if case == CaseType.ACTIVITY_RECOMMENDATION:
        return {
            "answer": "I do not have enough relevant guideline evidence for a personalized recommendation in this case.",
            "recommendations": [],
            "sources": [],
            "confidence": "low",
        }
    if case == CaseType.HEALTH_ALERT:
        return {
            "alert_type": "risk_flag",
            "title": "Clinical follow-up alert",
            "answer": "A follow-up check is due based on the available profile information. Please validate the patient record against the relevant screening schedule.",
            "sources": [],
            "urgency": "watch",
            "confidence": "low",
        }
    return {
        "answer": "A specialist referral is appropriate based on the information provided.",
        "specialist": "general practitioner or specialist depending on symptoms",
        "reasoning": "This situation requires a clinician to assess the patient beyond standard guidance.",
        "sources": [],
        "confidence": "low",
    }


def response_from_case(case: CaseType, query: str, profile: dict[str, Any], history: list[dict[str, Any]], retrieved: dict[str, Any]) -> dict[str, Any]:
    system_prompt, user_prompt = build_case_prompt(case, query, profile, history, retrieved)
    try:
        raw = _gemini_request(system_prompt, user_prompt)
        return _parse_json_response(raw)
    except Exception:
        return _fallback_response_for_case(case, retrieved)


def evaluate_health_alerts(profile: dict[str, Any], milestone_data: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    profile = profile or {}
    milestone_data = milestone_data or {}
    alerts: list[dict[str, Any]] = []

    age_years = float(profile.get("age_years", 0) or 0)
    age_months = float(profile.get("age_months", age_years * 12) or 0)

    if str(profile.get("cardiac_screening_status", "")).lower() == "overdue":
        alerts.append({
            "code": "CARDIAC_SCREENING_OVERDUE",
            "title": "Cardiac screening overdue",
            "message": "The patient has a cardiac screening status flagged as overdue. Follow the recommended timetable and recheck the last echocardiogram.",
            "severity": "watch",
        })

    if age_months >= 12 and str(profile.get("thyroid_status", "")).lower() in {"missing", "overdue", "not_done"}:
        alerts.append({
            "code": "THYROID_CHECK_OVERDUE",
            "title": "Thyroid screening due",
            "message": "Annual thyroid follow-up is important in Down Syndrome; consider checking TSH and free T4 if the child is overdue.",
            "severity": "watch",
        })

    if profile.get("hearing_test_status") == "overdue":
        alerts.append({
            "code": "HEARING_SCREENING_OVERDUE",
            "title": "Hearing screening overdue",
            "message": "Hearing checks should continue at regular intervals. A missed follow-up may identify a treatable issue.",
            "severity": "watch",
        })

    if profile.get("sudden_behavior_change") or str(profile.get("symptom_cluster", "")).lower() in {"neck pain", "refuses to walk", "sleep apnea", "mood change"}:
        alerts.append({
            "code": "NEUROLOGIC_OR_SLEEP_ALERT",
            "title": "Possible secondary cause of behavioral change",
            "message": "Sudden behavior change may reflect thyroid or sleep apnea rather than a primary psychiatric issue. Check for underlying medical contributors before assuming psychiatric cause.",
            "severity": "urgent",
        })

    if profile.get("adult_age") or age_years >= 18:
        if profile.get("memory_decline") or profile.get("cognitive_change"):
            alerts.append({
                "code": "COGNITIVE_DECLINE_REFERRAL",
                "title": "Memory or cognition change in adult patient",
                "message": "Cognitive decline in an adult with Down Syndrome warrants clinical assessment and specialist review.",
                "severity": "urgent",
            })

    if not alerts and milestone_data:
        milestone_data = milestone_data or {}
        if milestone_data.get("screening_overdue"):
            alerts.append({
                "code": "MILESTONE_SCREENING_OVERDUE",
                "title": "Milestone-based follow-up overdue",
                "message": "A patient milestone check indicates a screening follow-up is late.",
                "severity": "watch",
            })

    return alerts


class AgentPipeline:
    def __init__(self) -> None:
        self.pipeline = RAGPipeline()
        self.memory = AgentMemoryStore()

    def handle_message(self, user_input: str, session_id: str, profile: dict[str, Any] | None = None, k: int = 5) -> dict[str, Any]:
        session = self.memory.get_or_create(session_id, profile or {})
        session.add_message("user", user_input)

        retrieved = self.pipeline.retrieve(user_input, k)
        system_prompt, user_prompt = build_unified_prompt(
            user_input, session.profile, session.history, retrieved
        )
        try:
            payload = _parse_json_response(_gemini_request(system_prompt, user_prompt))
            case_value = payload.get("case")
            if case_value not in {item.value for item in CaseType}:
                raise ValueError("Model response did not include a valid case.")
            case = CaseType(case_value)
            result = {
                key: value for key, value in payload.items()
                if key not in {"case", "reason"}
            }
        except Exception:
            case = classify_case(user_input, session.profile)
            result = _fallback_response_for_case(case, retrieved)

        session.add_message("assistant", json.dumps(result, ensure_ascii=False))
        return {
            "case": case.value,
            "case_label": case.name,
            "result": result,
            "retrieval": retrieved,
        }

    def evaluate_alerts(self, profile: dict[str, Any], milestone_data: dict[str, Any] | None = None) -> dict[str, Any]:
        alerts = evaluate_health_alerts(profile, milestone_data)
        return {"alerts": alerts, "count": len(alerts)}


if __name__ == "__main__":
    print(classify_case("What screening tests should a newborn with Down Syndrome have?"))
