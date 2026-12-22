# 에이전트 설계 비교: FlowMat AI가 배울 것과 쓰지 않을 것

확인한 날짜: 2026-12-22. 모델을 호출하거나 에이전트를 실행해 재현한 결과는 없다. 문서와 소스를 읽은 것이다.

## 1. 결론

- **설계 벤치마크는 된다.** 공개 문서와 공개 소스만으로 도구, 권한, 문맥, 재시도, 기록, 비용 통제의 방식을 비교할 수 있다.
- **성능 벤치마크는 아니다.** 코딩 작업의 성적은 공정 초안의 품질을 말해 주지 않는다. 품질은 FlowMat의 [평가 설계][fm-eval]로 잰다.
- **가져올 것은 통제 장치다.** 긴 자율 루프, 셸, 파일 편집, 하위 에이전트는 지금 FlowMat에 맞지 않는다.

## 2. 비교 대상

| 대상 | 본 것 | 라이선스 (확인 방법) |
|---|---|---|
| Claude Code, Claude Agent SDK | 공식 문서만 | [Anthropic 상업 약관][cc-overview] (문서의 License 절) |
| [OpenAI Codex CLI][codex] `df2b809` | 소스 | Apache-2.0 (저장소 LICENSE) |
| [Gemini CLI][gemini] `153967b` | 소스, 저장소 문서 | Apache-2.0 (저장소 LICENSE) |
| [OpenHands Software Agent SDK][oh] `92af93a` | 소스 | MIT (저장소 LICENSE) |

코드나 문장을 옮기지 않았다. 나중에 코드를 가져오면 그 파일의 라이선스와 NOTICE를 다시 본다.

## 3. 비교표

"확인 못 함"은 이번에 읽은 범위에서 찾지 못했다는 뜻이다. 없다는 뜻이 아니다. 기본값은 판에 따라 바뀐다.

| 항목 | Claude Code / Agent SDK | Codex CLI | Gemini CLI | OpenHands SDK |
|---|---|---|---|---|
| 도구 정의 | 이름·설명·입력 스키마·처리 함수. `readOnlyHint`, `destructiveHint`는 참고 표시일 뿐 강제가 아니다 [1] | MCP 도구의 표시를 승인 판단에 쓴다 [6] | 도구마다 종류(읽기, 편집, 삭제, 실행 등)를 둔다 [9] | 행동마다 위험 등급을 매긴다 [12] |
| 권한 | 훅 → 거부 규칙 → 묻기 규칙 → 모드 → 허용 규칙 → 앱의 승인 함수 [2] | 승인 정책과 샌드박스(읽기 전용, 작업 폴더 쓰기, 전체)를 따로 정한다. 명령 규칙은 allow/prompt/forbidden [6] | `allow`/`deny`/`ask_user`. 사람이 없으면 묻기는 거부다 [8] | 확인 정책. "위험하면 확인"은 HIGH 이상과 UNKNOWN을 묻는다 [12] |
| 되돌릴 수 없는 일 | `destructiveHint` 기본 참. 파일 되감기는 셸 명령의 변경을 다 되돌리지 못한다 [1][3] | 읽기 전용 표시가 없으면, 파괴적·외부 접근 표시는 참으로 본다 [6] | 파일 변경 승인 뒤 그림자 Git에 체크포인트(켜야 함) [10] | 위험 등급에 따라 확인 [12] |
| 문맥·요약 | 한도에 가까우면 자동 요약. 요약 전 훅 [4] | 문맥 창의 90%(설정이 더 낮으면 그 값)에서 압축 [7] | 압축 임계값 기본 0.5 [9] | condenser 모듈 [13] |
| 하위 작업 | 새 문맥의 하위 에이전트, 마지막 답만 돌아온다. 깊이 기본 3 [4] | 깊이 기본 1, 동시 수 상한 [7] | 하위 에이전트 기본 30턴, 10분 [11] | delegate 도구 [13] |
| 실패·재시도 | 일시 오류는 최대 10번 지수 대기 [5]. 도구 실패는 `isError`로 모델에 알린다 [1] | 요청 4번, 스트림 5번 [7] | 최대 10번. 같은 도구 호출 5번이면 반복으로 본다 [9] | 5번. 막힘 감지 기본 켬 [13] |
| 기록·감사 | 세션 JSONL. OpenTelemetry는 프롬프트와 도구 내용을 기본으로 가린다. 승인 결정도 사건으로 남는다 [3][5] | 세션 JSONL. OTel 프롬프트 기록 기본 끔 [7] | OTel. 프롬프트 기록 설정 `logPrompts` 기본 참 [9] | 사건 저장소 [13] |
| 비용 한도 | 턴 수·금액 상한, 기본은 없음. 상한을 조금 넘을 수 있고 금액은 추정치다 [4] | 토큰 가중 예산 구조가 소스에 있다(기본 적용 여부 확인 못 함) [7] | 세션 턴 상한(기본 무제한). 금액 상한은 확인 못 함 [9] | 실행당 반복 500, 금액 상한은 선택 [13] |
| 평가 | 공식 평가 안내: 실제 과제 분포, 예외 사례, 자동 채점 [14] | 통합 테스트 모음. 모델 평가는 확인 못 함 [7] | 행동 평가(`evals/`): 모델이 맞는 행동을 고르는지 본다 [11] | 확인 못 함 |

## 4. FlowMat의 지금

FlowMat `dev` `efe4608`을 읽었다.

- [ADR-087][fm-087](Proposed): 첫 AI 결정은 "설명으로 시작"을 파일럿에서 켤지다. AI는 초안만 낸다. 순서 최적화는 compute의 일이다.
- [ADR-079][fm-079] 결정 11: 최적화와 AI는 다른 책임이다.
- [`modules.yml`][fm-mod] `ai`: `proposed`, Python 서비스, 범위 미정. [현재 능력][fm-cap]은 FM-AI-001~003 미착수, 설명으로 시작 PARTIAL.
- 코드: [`ProcessDraftService`][fm-svc]가 로그인·시간당·하루 한도를 보고 모델을 **한 번** 부른 뒤 서버 검사를 한다. 저장하지 않는다. 사람이 누르면 화면이 공개 API로 만든다. **원하는 "제안 → 사람 확인 → 기존 API" 구조가 이미 있다.**

## 5. 배울 것

| 배울 것 | 어디서 | FlowMat에 적용 |
|---|---|---|
| 모델에게 쓰기 수단을 주지 않는다. 지시문이 아니라 코드로 막는다 | 거부 규칙, 샌드박스 [2][6][8] | AI 경로에 원장·작업지시 쓰기 도구를 두지 않는다. 지금처럼 응답만 돌려준다 |
| 모르면 막는 쪽 | [6][8][12] | 분류 안 된 동작, 사람이 없는 실행은 거부 |
| 도구는 읽기 전용부터, 읽기·쓰기·되돌릴 수 없음을 선언 | [1][9] | 도구가 필요해지면 조회만. 표시는 문서일 뿐이고 권한 검사는 서버가 한다 |
| 상한은 여러 겹 | [4][9][13] | 사람당·하루 횟수(있음) + 호출당 출력 상한(있음) + 재시도 상한 + 월 예산 |
| 결정과 사용량을 남기고 내용은 가린다 | [3][5] | 아래 6절의 호출 기록 |
| 모델 행동을 회귀 평가 | [11][14] | ADR-087의 사례를 모델·지시문 바꿀 때마다 다시 돌린다 |

## 6. 지금 코드에서 켜기 전에 볼 것

읽어서 찾은 것이다. 실행해 확인하지 않았다.

1. **호출 기록이 없다.** 서비스와 모델 클래스가 토큰, 비용, 모델, 결과를 남기지 않는다. ADR-087 결정 3과 6은 토큰·비용·실패율을 돌아보라고 한다.
2. **재시도를 정하지 않았다.** 클라이언트에 `maxRetries`가 없다. SDK 기본은 2번이고 시간 초과도 다시 보낸다 [15]. 횟수 1번이 호출 3번, 대기 약 6분이 될 수 있다. 다시 보낸 호출의 과금 여부는 확인 못 함.
3. **`stop_reason`은 거절만 본다.** 출력 상한에서 잘린 답은 JSON 해석이 `try` 밖에서 실패해 502가 아닐 수 있다. 테스트로 확인해야 한다.
4. **모델을 바꾸면 다시 확인한다.** 기본은 `claude-opus-5-5`다. 더 새 Claude 5.6 계열은 생각을 끌 수 없고 `schema_enforcement_failed`라는 중단 사유가 있다 [15]. 평가 설계의 후보와 가격은 승인 때 다시 본다.

## 7. 쓰지 않을 것

| 코딩 에이전트의 것 | 쓰지 않는 까닭 |
|---|---|
| 셸, 파일 편집, 임의 코드 실행 | 업무 AI에 필요 없고 피해 범위가 넓다 (ADR-079 결정 6은 도메인 팩의 임의 코드 실행도 초기에 금지한다) |
| 긴 자율 루프, 하위 에이전트, 문맥 요약 | 초안은 호출 한 번이다. 비용과 실패 지점만 는다 |
| "항상 허용", 전부 자동 승인 모드, 모델이 매긴 위험 등급으로 자동 실행 | 원장 변경은 되돌리기가 아니라 정정만 된다 |
| 파일 되감기식 복구 | DB 업무에는 맞지 않는다. 앞으로 가는 정정(ADR-079 결정 7) |
| 다른 모델로 자동 대체 | ADR-087 결정 5 |

## 8. FlowMat의 첫 구조 제안

프레임워크를 들이지 않는다. 지금의 Java 구조를 유지하고 빈 곳만 채운다.

```
설명 → [로그인·한도] → 모델 1번 호출(도구 없음, 구조화 출력) → [서버 검사]
     → 초안 표시(저장 안 함) → 사람 확인 → 기존 공개 API(그 사람의 권한) → 저장
                  └ 호출 기록: 시각, 모델, 지시문 판, 토큰, 중단 사유, 결과, 지연 (설명 본문 제외)
```

순서:

1. **승인 전에도 할 수 있음(모델 호출 없음, FlowMat 저장소):** 가짜 모델로 잘린 답·재시도 테스트, 재시도 상한, 호출 기록 설계. 새 테이블은 FlowMat의 승인 규칙을 따른다.
2. **ADR-087 승인 뒤:** 평가 실행기, 평가 1회, 기준을 채우면 파일럿에서 켠다.
3. **나중에 기존 자료를 읽거나 바꾸는 제안이 필요할 때만:** 조회 전용 도구를 둔다. 제안을 `{대상, 바꿀 값, 근거, 읽은 판, 만료}`로 만들고, 사람이 그 내용을 확인하면 `requestId`와 함께 기존 API를 부른다. 판이 바뀌었으면 거절한다. 별도 ADR이 먼저다.

## 9. 열린 질문

1. AI의 자리: ADR-079 결정 10과 `modules.yml`은 Python 서비스, 구현(ADR-047)은 FlowMat의 Java 모듈이다. 언제 옮길지, 옮길지.
2. 호출 기록의 보관 기간과 개인정보 분류. ADR-088의 일별 개수에는 토큰·비용 칸이 없다.
3. ADR-087 결정 4·6의 숫자와 이름(모델, 상한, 예산, 책임자).
4. 공급자를 하나로 둘지. 평가 기준은 공급자와 무관하게 쓸 수 있다.

## 출처

모두 2026-12-22에 확인.

- [1] [Agent SDK: 사용자 도구][cc-tools]
- [2] [Agent SDK: 권한][cc-perm]
- [3] [Agent SDK: 세션][cc-sess], [파일 체크포인트][cc-ckpt], [관측][cc-obs]
- [4] [Agent SDK: 루프][cc-loop], [하위 에이전트][cc-sub]
- [5] [Claude Code: 오류와 재시도][cc-err], [모니터링][cc-mon]
- [6] Codex: `codex-rs/protocol/src/{protocol,config_types}.rs`, `core/src/mcp_tool_call.rs`, `execpolicy/README.md`
- [7] Codex: `model-provider-info/src/lib.rs`, `protocol/src/openai_models.rs`, `core/src/config/{mod,otel}.rs`, `core/src/rollout_budget.rs`, `rollout/src/recorder.rs`, `core/tests/suite/`
- [8] Gemini CLI: `docs/reference/policy-engine.md`
- [9] Gemini CLI: `docs/reference/configuration.md`, `docs/cli/telemetry.md`, `packages/core/src/services/loopDetectionService.ts`, `packages/core/src/tools/tools.ts`
- [10] Gemini CLI: `docs/cli/checkpointing.md`
- [11] Gemini CLI: `docs/core/subagents.md`, `evals/README.md`
- [12] OpenHands: `openhands-sdk/openhands/sdk/security/{risk,confirmation_policy}.py`
- [13] OpenHands: `openhands-sdk/openhands/sdk/{conversation,context,llm}/`, `openhands-tools/openhands/tools/delegate/`
- [14] [Claude 문서: 성공 기준과 평가][cl-eval]
- [15] Anthropic의 Claude API 참고 자료(claude-api 스킬, 2026-12-10판). [공식 SDK 문서][cl-sdk]

[fm-087]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/architecture/adr/ADR-087-first-ai-decision.md
[fm-079]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/architecture/adr/ADR-079-product-family.md
[fm-eval]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/domain/process-draft-evaluation.md
[fm-mod]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/modules.yml
[fm-cap]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/status/CURRENT_CAPABILITIES.md
[fm-svc]: https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/flowmat_backend/modules/workflow/src/main/java/org/myweb/flowmat/domain/workflow/application/ProcessDraftService.java
[codex]: https://github.com/openai/codex
[gemini]: https://github.com/google-gemini/gemini-cli
[oh]: https://github.com/OpenHands/software-agent-sdk
[cc-overview]: https://code.claude.com/docs/en/agent-sdk/overview
[cc-tools]: https://code.claude.com/docs/en/agent-sdk/custom-tools
[cc-perm]: https://code.claude.com/docs/en/agent-sdk/permissions
[cc-sess]: https://code.claude.com/docs/en/agent-sdk/sessions
[cc-ckpt]: https://code.claude.com/docs/en/agent-sdk/file-checkpointing
[cc-obs]: https://code.claude.com/docs/en/agent-sdk/observability
[cc-loop]: https://code.claude.com/docs/en/agent-sdk/agent-loop
[cc-sub]: https://code.claude.com/docs/en/agent-sdk/subagents
[cc-err]: https://code.claude.com/docs/en/errors
[cc-mon]: https://code.claude.com/docs/en/monitoring-usage
[cl-eval]: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests
[cl-sdk]: https://platform.claude.com/docs/en/cli-sdks-libraries/overview
