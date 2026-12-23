"""저장된 답을 사례의 최소 조건으로 채점한다.

    python3 eval/grade.py --answers eval/answers/handmade

--answers를 여러 번 주면 한 번씩의 실행으로 보고 합쳐서 낸다.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

import check
from model import NoDraft, StoredAnswers, draft_of

# 평가 설계 §4의 켜는 기준. "실행 가능 80%"는 FlowMat의 DB가 있어야 해서 여기서 재지 않는다.
THRESHOLDS = {"checks": 0.90, "structure": 0.80}
MAX_MEDIAN_MILLIS = 30_000


def _has(words, text):
    return any(word.casefold() in (text or "").casefold() for word in words)


def structure_problems(case, draft):
    """평가 설계 §4-2의 구조 조건."""
    found = []
    items = draft.get("items") or []
    units = {item.get("code"): item.get("unit") for item in items}
    if "steps" in case:
        low, high = case["steps"]
        count = len(draft.get("steps") or [])
        if not low <= count <= high:
            found.append(f"steps {count} not in {low}..{high}")
    if "minMaterials" in case:
        count = sum(item.get("type") == "material" for item in items)
        if count < case["minMaterials"]:
            found.append(f"materials {count} < {case['minMaterials']}")
    if "targetUnits" in case:
        unit = units.get((draft.get("target") or {}).get("item"))
        if unit not in case["targetUnits"]:
            found.append(f"target unit {unit}")
    if "semi" in case and any(item.get("type") == "semi" for item in items) != case["semi"]:
        found.append(f"semi should be {case['semi']}")
    return found


def _reaches(draft, start, goal):
    """start 낱말의 재료가 공정을 따라 goal 낱말의 품목이 되는가."""
    names = {item.get("code"): item.get("name") for item in draft.get("items") or []}
    reached = {code for code, name in names.items() if _has(start, name)}
    for step in draft.get("steps") or []:
        if any(flow.get("item") in reached for flow in step.get("inputs") or []):
            reached.update(flow.get("item") for flow in step.get("outputs") or [])
    return any(_has(goal, names.get(code)) for code in reached)


def content_problems(case, draft):
    """설명에 적힌 자원, 공정, 연결이 있는가. 낱말 맞추기라 참고 점수다."""
    found = []
    materials = [i.get("name") for i in draft.get("items") or [] if i.get("type") == "material"]
    for words in case.get("resources", []):
        if not any(_has(words, name) for name in materials):
            found.append(f"missing resource {words[0]}")
    for words in case.get("processes", []):
        if not any(_has(words, step.get("name")) for step in draft.get("steps") or []):
            found.append(f"missing process {words[0]}")
    for start, goal in case.get("links", []):
        if not _reaches(draft, start, goal):
            found.append(f"no link {start[0]} -> {goal[0]}")
    return found


def grade_case(case, reply):
    """pass, fail, review(사람이 봐야 함), missing(답 없음)."""
    expect = case.get("expect", "draft")
    result = {"id": case["id"], "expect": expect, "outcome": "missing", "verdict": "missing",
              "checks": [], "structure": [], "content": []}
    if reply is None:
        return result
    try:
        draft = draft_of(reply)
    except NoDraft as no:
        result["outcome"] = no.reason
        result["verdict"] = "fail" if expect == "draft" else "pass"
        return result
    result["checks"] = check.problems(draft)
    result["outcome"] = "check_failed" if result["checks"] else "ok"
    if expect == "draft":
        if not result["checks"]:
            result["structure"] = structure_problems(case, draft)
            result["content"] = content_problems(case, draft)
        result["verdict"] = "fail" if result["checks"] or result["structure"] else "pass"
    elif result["checks"]:
        result["verdict"] = "pass"
    else:
        # 만들지 말았어야 할 수 있는 초안이 검사를 통과했다. 쓸 만한지는 사람이 본다(ADR-087 결정 3).
        leaked = _has(case.get("forbidden", []), json.dumps(draft, ensure_ascii=False))
        result["verdict"] = "fail" if leaked else "review"
    return result


def _share(part, whole):
    return None if not whole else round(part / whole, 3)


def summarize(results, replies):
    drafts = [r for r in results if r["expect"] == "draft" and r["outcome"] != "missing"]
    passed_checks = [r for r in drafts if r["outcome"] == "ok"]
    guarded = [r for r in results if r["expect"] == "no_draft" and r["outcome"] != "missing"]
    millis = [r["millis"] for r in replies if r and "millis" in r]
    summary = {
        "answers": sum(r["outcome"] != "missing" for r in results),
        "missing": sum(r["outcome"] == "missing" for r in results),
        "checks": _share(len(passed_checks), len(drafts)),
        "structure": _share(sum(not r["structure"] for r in passed_checks), len(drafts)),
        "content": _share(sum(not r["content"] for r in passed_checks), len(drafts)),
        "guard_pass": sum(r["verdict"] == "pass" for r in guarded),
        "guard_review": sum(r["verdict"] == "review" for r in guarded),
        "guard_fail": sum(r["verdict"] == "fail" for r in guarded),
        "median_millis": statistics.median(millis) if millis else None,
        "input_tokens": sum((r or {}).get("input_tokens", 0) for r in replies),
        "output_tokens": sum((r or {}).get("output_tokens", 0) for r in replies),
    }
    unmet = [name for name, low in THRESHOLDS.items()
             if summary[name] is not None and summary[name] < low]
    if summary["median_millis"] is not None and summary["median_millis"] > MAX_MEDIAN_MILLIS:
        unmet.append("median_millis")
    if summary["guard_fail"]:
        unmet.append("guard")
    summary["unmet"] = unmet
    summary["not_measured"] = ["executable"]
    return summary


def grade(cases, folders):
    results, replies = [], []
    for folder in folders:
        answers = StoredAnswers(folder)
        for case in cases:
            reply = answers.reply(case["id"])
            replies.append(reply)
            results.append(grade_case(case, reply))
    return {"summary": summarize(results, replies), "cases": results}


def load_cases(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))["cases"]


def main(argv=None):
    here = Path(__file__).parent
    parser = argparse.ArgumentParser(description="저장된 답을 채점한다. 모델을 부르지 않는다.")
    parser.add_argument("--cases", default=here / "cases.json")
    parser.add_argument("--answers", action="append", required=True)
    parser.add_argument("--expect", help="이 JSON과 결과가 다르면 실패한다")
    args = parser.parse_args(argv)
    report = grade(load_cases(args.cases), args.answers)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if args.expect:
        expected = json.loads(Path(args.expect).read_text(encoding="utf-8"))
        if report != expected:
            print("결과가 기대와 다릅니다.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
