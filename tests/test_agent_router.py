import json
import unittest
from unittest.mock import Mock, patch

from src.agent_runtime import (
    AgentMemoryStore,
    AgentPipeline,
    CaseType,
    _fallback_result,
    build_case_prompt,
    build_unified_prompt,
    classify_case,
    evaluate_health_alerts,
)


class AgentRouterTests(unittest.TestCase):
    def test_classify_medical_question(self):
        result = classify_case("What screening tests should a newborn with Down Syndrome have?")
        self.assertEqual(result, CaseType.MEDICAL_QUESTION)

    def test_case_prompt_includes_evidence_context(self):
        system_prompt, user_prompt = build_case_prompt(
            CaseType.MEDICAL_QUESTION,
            "What are the signs of sleep apnea?",
            {"age_years": 7},
            [],
            {"chunks": [{"text": "Sleep apnea is common in Down Syndrome.", "filename": "sample.pdf", "page_label": "5"}]},
        )
        self.assertIn("evidence_context", user_prompt)
        self.assertIn("Sleep apnea is common in Down Syndrome.", user_prompt)
        self.assertIn("system prompt", system_prompt.lower())

    def test_unified_prompt_contains_routing_and_answer_instructions(self):
        system_prompt, user_prompt = build_unified_prompt(
            "What are the signs of sleep apnea?",
            {"age_years": 7},
            [],
            {"chunks": [{"text": "Sleep apnea is common in Down Syndrome."}]},
        )
        self.assertIn("single-call", system_prompt)
        self.assertIn('"case":"case_1"', system_prompt)
        self.assertIn("evidence_context", user_prompt)

    def test_handle_message_uses_one_model_call_for_routing_and_answer(self):
        pipeline = AgentPipeline.__new__(AgentPipeline)
        pipeline.memory = AgentMemoryStore()
        pipeline.pipeline = Mock()
        pipeline.pipeline.retrieve.return_value = {"chunks": []}
        model_response = {
            "case": "case_1",
            "reason": "The user asked a factual question.",
            "answer": "I don't have reliable information on this topic.",
            "sources": [],
            "can_answer": False,
            "confidence": "low",
        }

        with patch("src.agent_runtime._gemini_request", return_value=json.dumps(model_response)) as request:
            response = pipeline.handle_message("What is this?", "single-call-test")

        self.assertEqual(request.call_count, 1)
        self.assertEqual(response["case"], "case_1")
        self.assertEqual(response["result"]["answer"], model_response["answer"])

    def test_evaluate_alerts_for_overdue_screening(self):
        profile = {
            "age_years": 2,
            "down_syndrome_type": "standard trisomy 21",
            "cardiac_screening_status": "overdue",
            "last_thyroid_check": "2023-02-01",
        }
        alerts = evaluate_health_alerts(profile, {})
        self.assertTrue(any(alert["code"] == "CARDIAC_SCREENING_OVERDUE" for alert in alerts))

    def test_fallback_keeps_retrieved_evidence_when_generation_is_unavailable(self):
        result = _fallback_result({
            "chunks": [{
                "filename": "guideline.pdf",
                "page_label": 12,
                "similarity": 0.72,
                "text": "Children with Down Syndrome should receive regular screening.",
                "metadata": {},
            }],
        })
        self.assertTrue(result["can_answer"])
        self.assertEqual(result["generation_status"], "fallback_extracts")
        self.assertIn("regular screening", result["answer"])
        self.assertEqual(result["sources"][0]["page"], 12)


if __name__ == "__main__":
    unittest.main()
