"""FlowMat의 ProcessDraftCheck(Java)를 옮긴 것. 정본은 Java다.

옮긴 기준: Dev-Forge-Regime/FlowMat dev 641933a,
flowmat_backend/modules/workflow/.../application/ProcessDraftCheck.java
"""
import re

UNITS = {"kg", "g", "t", "l", "ml", "ea", "m", "cm", "mm"}
TYPES = {"material", "semi", "product"}
CODE = re.compile(r"[A-Z0-9][A-Z0-9-]{0,19}")
MAX_QUANTITY = 1_000_000


def _text(problems, what, value, limit):
    if value is None or not value.strip() or len(value) > limit:
        problems.append(f"The {what} is empty or over {limit} characters.")


def _flow(problems, step, flow, types):
    if flow is None or flow.get("item") not in types:
        item = None if flow is None else flow.get("item")
        problems.append(f"Step {step.get('name')} names an item that is not listed: {item}.")
        return False
    quantity = flow.get("quantity") or 0
    if not 0 < quantity <= MAX_QUANTITY:
        problems.append(f"Step {step.get('name')} has {quantity} of {flow['item']}.")
        return False
    return True


def problems(draft):
    """모양이 맞는 초안(shape.load를 통과한 dict)의 문제 목록. 비어 있으면 통과다."""
    found = []
    _text(found, "title", draft.get("title"), 60)
    if len(draft.get("summary") or "") > 200:
        found.append("The summary is over 200 characters.")
    items = draft.get("items") or []
    steps = draft.get("steps") or []
    if not 2 <= len(items) <= 30:
        found.append(f"A draft has 2 to 30 items, not {len(items)}.")
    if not 1 <= len(steps) <= 12:
        found.append(f"A draft has 1 to 12 steps, not {len(steps)}.")

    types = {}
    for item in items:
        code = None if item is None else item.get("code")
        if code is None or not CODE.fullmatch(code):
            found.append(f"Item code {code} is not upper-case letters, digits and dashes.")
            continue
        if code in types:
            found.append(f"Item {code} is listed twice.")
        types[code] = item.get("type")
        _text(found, f"name of {code}", item.get("name"), 60)
        if item.get("type") not in TYPES:
            found.append(f"Item {code} has type {item.get('type')}.")
        if item.get("unit") not in UNITS:
            found.append(f"Item {code} has unit {item.get('unit')}.")

    names = set()
    made_by = {}
    for index, step in enumerate(steps):
        if step is None:
            found.append(f"Step {index + 1} is empty.")
            continue
        name = step.get("name")
        _text(found, f"step {index + 1} name", name, 50)
        if name is not None:
            if name in names:
                found.append(f"Step {name} is listed twice.")
            names.add(name)
        minutes = step.get("minutes") or 0
        if not 0 <= minutes <= 10_080:
            found.append(f"Step {name} takes {minutes} minutes.")
        outputs = step.get("outputs") or []
        if not outputs:
            found.append(f"Step {name} makes nothing.")
        for flow in step.get("inputs") or []:
            if not _flow(found, step, flow, types):
                continue
            code = flow["item"]
            if types[code] == "product":
                found.append(f"Step {name} uses the product {code}.")
            if types[code] == "semi" and made_by.get(code, index) >= index:
                found.append(f"Step {name} uses {code} before a step makes it.")
        for flow in outputs:
            if not _flow(found, step, flow, types):
                continue
            code = flow["item"]
            if types[code] == "material":
                found.append(f"Step {name} makes the material {code}.")
            elif code in made_by:
                found.append(f"{code} is made by more than one step.")
            else:
                made_by[code] = index
    for code, kind in types.items():
        if kind in ("semi", "product") and code not in made_by:
            found.append(f"No step makes {code}.")

    target = draft.get("target")
    if target is None or types.get(target.get("item")) != "product":
        found.append("The target is not one of the products.")
    else:
        quantity = target.get("quantity") or 0
        if not 0 < quantity <= MAX_QUANTITY:
            found.append(f"The target quantity {quantity} is not more than 0 and at most 1,000,000.")
    return found
