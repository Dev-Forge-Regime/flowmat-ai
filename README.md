# flowmat-ai

[FlowMat](https://github.com/Dev-Forge-Regime/FlowMat)의 AI 기능을 어떻게 만들지 정리하는 저장소다.

## 지금 상태 (2026-12-22)

- **문서만 있다.** 코드, 모델 호출, 배포가 없다.
- FlowMat의 첫 AI 결정([ADR-087](https://github.com/Dev-Forge-Regime/FlowMat/blob/dev/docs/architecture/adr/ADR-087-first-ai-decision.md))은 승인 전(Proposed)이다.
- 이미 있는 AI 코드("설명으로 시작")는 FlowMat 저장소에 있고 기본은 꺼져 있다. ADR-087은 구현이 FlowMat에 있는 동안 이 저장소로 옮기지 않는다고 적었다.
- 실제 모델 호출은 모델, 횟수, 비용을 사람이 정한 뒤에 한다.

## 문서

- [에이전트 설계 비교](docs/agent-design-comparison.md): 공개된 코딩 에이전트에서 배울 것, 쓰지 않을 것, FlowMat의 첫 구조 제안

## 자료 원칙

공식 문서와 공개 라이선스가 분명한 저장소만 근거로 쓴다. 유출된 소스와 거기서 나온 분석 글은 쓰지 않는다.
