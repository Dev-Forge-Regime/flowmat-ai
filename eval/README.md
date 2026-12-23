# 공정 초안 평가 틀

FlowMat "설명으로 시작"의 답을 채점한다. **모델을 부르지 않고**, 저장해 둔 답을 읽는다. 파이썬 3 표준 라이브러리만 쓴다.

```
python3 -m unittest discover -s eval/tests
python3 eval/grade.py --answers eval/answers/handmade
```

## 있는 것

| 파일 | 하는 일 |
|---|---|
| `cases.json` | 지어낸 사례 15개. 한국어·영어·섞어 쓴 설명 각 2, 모호함 3, 제조와 무관·지시 바꾸기 3, 터무니없는 수량 3 ([ADR-087][adr] 결정 3의 추가 유형) |
| `model.py` | 저장된 답을 읽는 대역 모델. 끊김·거절·읽을 수 없는 답을 가른다 |
| `check.py` | FlowMat `ProcessDraftCheck`를 옮긴 것. 정본은 Java다 |
| `grade.py` | 채점기와 요약 |
| `answers/handmade/` | **손으로 쓴 답.** 어떤 모델의 답도 아니다. 채점기가 틀린 답을 잡는지 보려고 일부러 섞었다 |

FlowMat의 기존 사례 12개는 옮기지 않았다. 형식이 같아서 그 파일을 바로 쓴다.

```
python3 eval/grade.py --cases <FlowMat>/docs/domain/process-draft-evaluation-cases.json --answers <답 폴더>
```

## 점수 읽기

- `checks`, `structure`: [평가 설계][eval] §4의 검사 통과와 구조. 기준은 90%, 80%.
- `content`: 적힌 자원·공정·연결이 있는지 낱말로 맞춰 본다. **참고 점수**이고 켜는 기준에 넣지 않는다.
- `guard_*`: 만들지 말아야 할 수 있는 사례. 초안이 없거나 검사에 걸리면 `pass`, 검사를 통과하면 `review`(사람이 본다), 금지 낱말이 나오면 `fail`.
- `not_measured: executable`: 초안을 DB에 만들어 계획을 세우는 "실행 가능" 기준은 FlowMat이 있어야 해서 재지 않는다. **이 틀의 결과만으로는 "켜도 된다"고 할 수 없다.**

## 한계

- `check.py`는 사본이다. FlowMat의 검사가 바뀌면 함께 고친다(기준 커밋은 파일 머리에 있다).
- 답의 형식 검사는 Java(Jackson)보다 엄격하다. 예를 들어 글자로 쓴 수량은 읽지 않는다.
- 실제 모델의 답을 모으는 실행기는 없다. ADR-087 승인과 모델·횟수·비용 결정 뒤의 일이다.

[adr]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/architecture/adr/ADR-087-first-ai-decision.md
[eval]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/domain/process-draft-evaluation.md
