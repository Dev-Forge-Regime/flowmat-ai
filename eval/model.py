"""저장된 답을 읽는 대역 모델. 네트워크를 쓰지 않는다.

답 파일: <답 폴더>/<사례 id>.json
  {"model": "...", "stop_reason": "end_turn", "text": "<모델이 낸 글>",
   "input_tokens": 0, "output_tokens": 0, "millis": 0}
토큰과 시간은 없어도 된다.
"""
import json
from pathlib import Path

_STRING = (str,)
_NUMBER = (int, float)
_ITEM = {"code": _STRING, "name": _STRING, "type": _STRING, "unit": _STRING}
_FLOW = {"item": _STRING, "quantity": _NUMBER}
_STEP = {"name": _STRING, "inputs": [_FLOW], "outputs": [_FLOW], "minutes": (int,)}
_DRAFT = {"title": _STRING, "summary": _STRING, "items": [_ITEM], "steps": [_STEP],
          "target": _FLOW}


class NoDraft(Exception):
    """답이 초안이 아니다. reason은 FlowMat의 결과 이름을 따른다."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _matches(value, shape):
    if value is None:
        return True
    if isinstance(shape, dict):
        return isinstance(value, dict) and all(_matches(value.get(k), v) for k, v in shape.items())
    if isinstance(shape, list):
        return isinstance(value, list) and all(_matches(v, shape[0]) for v in value)
    return isinstance(value, shape) and not isinstance(value, bool)


class StoredAnswers:
    def __init__(self, folder):
        self.folder = Path(folder)

    def reply(self, case_id):
        path = self.folder / f"{case_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def draft_of(reply):
    stop = reply.get("stop_reason")
    if stop == "refusal":
        raise NoDraft("refusal")
    if stop in ("max_tokens", "model_context_window_exceeded"):
        raise NoDraft("truncated")
    if stop not in (None, "end_turn", "stop_sequence"):
        raise NoDraft("unfinished")
    try:
        draft = json.loads(reply.get("text") or "")
    except json.JSONDecodeError:
        raise NoDraft("unreadable") from None
    if not isinstance(draft, dict) or not _matches(draft, _DRAFT):
        raise NoDraft("unreadable")
    return draft
