import json
import tempfile
import unittest
from pathlib import Path

from tests.run_rag_evaluation import choose_questions, parse_questions, profile_for, write_log


class RagEvaluationTests(unittest.TestCase):
    def test_questions_file_has_all_cases_and_at_least_ten_questions(self):
        questions = parse_questions(Path("questions_to_use.md").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(questions), 10)
        self.assertEqual({question["expected_case"] for question in questions}, {"case_1", "case_2", "case_3", "case_4"})

    def test_sampling_is_reproducible_and_covers_all_cases(self):
        questions = parse_questions(Path("questions_to_use.md").read_text(encoding="utf-8"))
        first = choose_questions(questions, 10, 123)
        second = choose_questions(questions, 10, 123)
        self.assertEqual(first, second)
        self.assertEqual({question["expected_case"] for question in first}, {"case_1", "case_2", "case_3", "case_4"})

    def test_profiles_rotate_and_question_overrides_apply(self):
        profiles = [profile_for("Q1", index) for index in range(5)]
        self.assertEqual(len({profile["profile_id"] for profile in profiles}), 5)
        self.assertEqual(profile_for("Q25", 0)["symptom_cluster"], "neck pain")

    def test_write_log_overwrites_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "rag_test_log.json"
            write_log({"sample_size": 1, "results": []}, output)
            write_log({"sample_size": 2, "results": [{"question": "new"}]}, output)
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["sample_size"], 2)
            self.assertEqual(len(payload["results"]), 1)


if __name__ == "__main__":
    unittest.main()