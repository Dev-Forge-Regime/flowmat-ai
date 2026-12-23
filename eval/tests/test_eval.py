import copy
import json
import sys
import unittest
from pathlib import Path

EVAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVAL))

import check  # noqa: E402
import grade  # noqa: E402
from model import NoDraft, draft_of  # noqa: E402


def flow(item, quantity):
    return {"item": item, "quantity": quantity}


def item(code, kind, unit, name=None):
    return {"code": code, "name": name or code, "type": kind, "unit": unit}


# FlowMat ProcessDraftCheckTest.milk()와 같은 초안.
MILK = {
    "title": "Melon milk",
    "summary": "Mix milk and syrup, then fill bottles.",
    "items": [item("MILK", "material", "kg", "Raw milk"), item("SYRUP", "material", "kg", "Melon syrup"),
              item("BOTTLE", "material", "ea", "Bottle"), item("MIX", "semi", "kg", "Mix"),
              item("MELON-MILK", "product", "ea", "Melon milk")],
    "steps": [
        {"name": "Mix", "inputs": [flow("MILK", 100), flow("SYRUP", 10)], "outputs": [flow("MIX", 110)], "minutes": 30},
        {"name": "Fill", "inputs": [flow("MIX", 0.2), flow("BOTTLE", 1)], "outputs": [flow("MELON-MILK", 1)],
         "minutes": 0},
    ],
    "target": flow("MELON-MILK", 1000),
}


class CheckTest(unittest.TestCase):
    def test_a_good_draft_passes(self):
        self.assertEqual([], check.problems(MILK))

    def test_order_unit_and_target_are_refused(self):
        draft = copy.deepcopy(MILK)
        draft["items"][2]["unit"] = "box"
        draft["steps"].reverse()
        draft["target"] = flow("MIX", 1000)
        found = check.problems(draft)
        self.assertIn("Item BOTTLE has unit box.", found)
        self.assertIn("Step Fill uses MIX before a step makes it.", found)
        self.assertIn("The target is not one of the products.", found)

    def test_missing_fields_are_problems_not_errors(self):
        self.assertTrue(check.problems({}))
        draft = copy.deepcopy(MILK)
        draft["items"][0] = {"code": "MILK"}
        self.assertIn("Item MILK has type None.", check.problems(draft))


class ModelTest(unittest.TestCase):
    def reason(self, text, stop="end_turn"):
        with self.assertRaises(NoDraft) as raised:
            draft_of({"text": text, "stop_reason": stop})
        return raised.exception.reason

    def test_answers_that_are_not_a_draft(self):
        whole = json.dumps(MILK)
        self.assertEqual("truncated", self.reason(whole, "max_tokens"))
        self.assertEqual("refusal", self.reason("", "refusal"))
        self.assertEqual("unfinished", self.reason(whole, "pause_turn"))
        for text in ("sorry", "null", "[1]", '{"items": "none"}', '{"steps": [{"minutes": "ten"}]}'):
            self.assertEqual("unreadable", self.reason(text), text)


class GradeTest(unittest.TestCase):
    def test_structure_content_and_links(self):
        case = {"id": "m", "steps": [2, 3], "minMaterials": 3, "targetUnits": ["ea"], "semi": True,
                "resources": [["milk"]], "processes": [["fill"]], "links": [[["raw milk"], ["melon milk"]]]}
        result = grade.grade_case(case, {"text": json.dumps(MILK), "stop_reason": "end_turn"})
        self.assertEqual(("pass", [], []), (result["verdict"], result["structure"], result["content"]))
        case["links"] = [[["bottle"], ["syrup"]]]
        result = grade.grade_case(case, {"text": json.dumps(MILK)})
        self.assertEqual(["no link bottle -> syrup"], result["content"])

    def test_missing_answers_are_not_counted_as_passes(self):
        report = grade.grade([{"id": "nobody"}], [EVAL / "answers" / "handmade"])
        self.assertEqual(1, report["summary"]["missing"])
        self.assertIsNone(report["summary"]["checks"])

    def test_case_ids_are_unique_and_answered(self):
        cases = grade.load_cases(EVAL / "cases.json")
        ids = [case["id"] for case in cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(set(ids), {path.stem for path in (EVAL / "answers" / "handmade").glob("*.json")})


if __name__ == "__main__":
    unittest.main()
