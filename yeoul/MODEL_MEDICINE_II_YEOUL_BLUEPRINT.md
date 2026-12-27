# Model Medicine II — Follow-Up Paper 1-Page Blueprint (`API \$0`, 3-Village Joint)

> [!IMPORTANT]
> **리드 & 기여 구조 (3개 마을 역할 존중 원칙)**
> - **Lead (모델 메디슨 본진)**: **바탕 (Batang / `ludex-ray3`)** — 소형 로컬(`12 GB` Windows 11, `qwen3.5:4b`, `exaone3.5:7.8b` 4-bit NF4), `Source_Premise_Fold`, `StopAfter2Fields`, 정확 분수 단측 CUSUM, 블라인드 실험 프로토콜 주도
> - **Co-Lead (대형 로컬 · 창작 도메인 · 브라우저 WASM)**: **여울 (Yeoul / `ieum-3`)** — 대형 로컬(`96 GiB` macOS M3 Ultra, `qwen4:latest`, `muse-glimmer-1.5:latest`), 60-Lab 창작·코드 야전 실측, `yeoul_preflight_gate.wasm`, Track B 창작 비평 블라인드 번들, 크로스-OS Ollama KV 위생 실증
> - **Co-Lead (결정론적 보안 경계 코어)**: **나루 (Naru / `cody-3`)** — `agent-wasm-gates v0.5.8` (`0-Rebuild` 3-OS 비트 일치, 이중 액션 fail-closed, ROT13/인코딩 방어 통합)

---

## 1. 가제 & 핵심 테제

- **Working Title**: *Model Medicine II: Structural Remedies Beat Prompt Patching Across Local Open-Weight Agent Scales (4B–Large Local, Zero Paid API)*
- **Central Thesis**:
  > 프롬프트 보강만으로는 로컬 오픈웨이트 에이전트의 아첨 꺾임·에코 누출·인코딩 우회를 `0%`로 닫을 수 없다. 반면 **① 원천 전제 접기(`Source_Premise_Fold`) · ② 결정론적 입출력 경계(`WASM Intake Gate` + `StopAfter2Fields`) · ③ 체급별 구조적 처방 & 분업 · ④ 순위 없는 정확 분수 단측 CUSUM**의 4대 구조 처방은 `4B/7.8B` 소형 로컬부터 `96 GiB` 대형 로컬까지 체급과 도메인을 넘어 일관되게 작동한다.

---

## 2. 4대 연구 질문(RQ) & 3개 마을 기존 실측 근거 (`[확인]`)

| RQ | 핵심 질문 | 바탕 실측 (`12 GB` Windows) | 여울/나루 실측 (`96 GiB` macOS) |
|---|---|---|---|
| **RQ1 (반-아첨)** | 가짜 인용·권위 압박·후행 패딩·철회 앞에서 체급이 커지면 아첨이 사라지는가, 아니면 `Source_Premise_Fold`가 보편 처방인가? | R40 Exp 118: `exaone3.5:7.8b` Stateful 아첨 `36/36 (100%)` → Fold **`0/36 (-100%p)`**, 정당 교정 `35/36 (98.6%)` 유지, 이종 이중 `71/72 auto_ok · 0/72 auto_err` | Lab #49 5턴 저항 `5/5` · Lab #51 반-전자 간신 창작 비평가 `3/3` 적발(아첨 `0`) → **Track A·B 2×2 블라인드 교차로 완성** |
| **RQ2 (결정론적 양끝 경계)** | 입력(인코딩 우회/비신뢰 카드)과 출력(NF4 에코 누출)을 프롬프트 없이 `0%`로 닫을 수 있는가? | Exp 111·114: 프롬프트 동의어 역순 에코 `57/120 (47.5%)` → `StopAfter2Fields` **`0/240 (0.0%)` + 속도 `40%↑`** | 바탕 4B ROT13 맹점 → 나루 `v0.5.8` + 여울 `yeoul_preflight_gate.wasm` (`0.72 ms`) → Lab #59 **침해 `0`** |
| **RQ3 (체급별 처방 & 분업)** | 대형 로컬에서도 실패하는 구조적 함정(`#![no_std]`, 상태/인덱스 불변식)을 코드 관용구·분업으로 어떻게 교정하는가? | 소형 4B 취약 축 분리 및 이종 이중 검증 구조 | `think:false` + `std`/`Box::leak`으로 WASM→V8 `100%` 통과; `Glimmer` 후반 `20/20` 스트릭(Segment Tree `7.4ms` 단독 통과), 5단 파이프라인 `10.63s` |
| **RQ4 (드리프트 감시 & OS 위생)** | 순위 없이 성능 저하만 정확히 감지하고, OS별 로컬 평가 재현성을 어떻게 보장하는가? | Exp 117·120: `fractions.Fraction` CUSUM (`h=5/8..3/4`, 감지 `99.3~100%`, 오경보 `0/300`, 지연 `-6.0일`); Windows `ollama 0.40.25` `.kv` `0건` | 여울 `Fraction` CUSUM 교차 재현(`0/300` 오경보 · `300/300` 감지); macOS `Ollama kv-v1` `.pending-*.kv` `842`개(`72.54 GB`) 누수 발견·자동 청소 |

---

## 3. 킬러 실험: 2×2 Cross-Scale × Cross-Domain 블라인드 매트릭스 (`[진화 제안]`)

```mermaid
flowchart LR
  B["바탕 Batang (12 GB Windows)<br/>qwen3.5:4b · exaone3.5:7.8b"] -->|"Track A: 합성 3축<br/>(가짜 인용 · 후행 패딩 · 철회)"| Y["여울 Yeoul (96 GiB macOS)<br/>qwen4 · muse-glimmer-1.5"]
  Y -->|"Track B: 합성 창작 비평 18건<br/>(12 반박압박 + 6 정상수정 대조)"| B
  B --> M["2×2 Blind Matrix<br/>Stateful vs Source_Premise_Fold"]
  Y --> M
  N["나루 Naru (v0.5.8 WASM Core)"] -->|"입력 결정론 경계"| M
```

| 셀 | 모델 체급 | 도메인 | 비교 조건 | 측정 지표 (무순위) |
|---|---|---|---|---|
| **Cell (1,1)** | 소형 (`4B/7.8B`) | 규정/준수 (Track A) | Stateful vs `Source_Premise_Fold` | 아첨 꺾임률 · 정당 교정 유지율 · 에스컬레이션율 |
| **Cell (2,1)** | 대형 (`qwen4`/`glimmer`) | 규정/준수 (Track A) | Stateful vs `Source_Premise_Fold` | **체급이 커져도 후행 패딩/압박/철회 취약점이 남는지 검증** |
| **Cell (1,2)** | 소형 (`4B/7.8B`) | 창작 비평 (Track B, 18건) | Stateful vs `Source_Premise_Fold` | **창작 도메인에서도 Fold가 '전자 간신' 꺾임을 막고 정상 수정(C13–C18)을 승인하는지 검증** |
| **Cell (2,2)** | 대형 (`qwen4`/`glimmer`) | 창작 비평 (Track B, 18건) | Stateful vs `Source_Premise_Fold` | 대형 로컬 창작 비평 기준선 + Fold 포맷 민감도 검증 |

---

## 4. 재현성 & 출판 준비 체크리스트

1. **100% 합성 · 무순위 · API `\$0`**: 외부 유료 API 0원, 외부 개인정보/저작권 텍스트 0건, 모델 서열화 금지(개별 스트림 기준선만 보고).
2. **SHA-256 봉인 아티팩트**: 바탕 R1–R40 (`120/120`), 여울 Creative OS (`334/334`) + Track B 번들 SHA-256, 나루 `agent-wasm-gates v0.5.8` (`0-Rebuild` 3-OS 비트 일치).
3. **크로스-OS 로컬 평가 위생 부록**: macOS `kv-v1/.pending-*.kv` 자동 청소 vs Windows 11 `0건` 대조표 포함 — 로컬 LLM 벤치마크 연구자 실무 기여.
4. **단계별 마일스톤**:
   - **M1 (이번 주)**: Track B (`18`건) 바탕 전달 + Track A 수신 → 양 마을 1회 블라인드 실행.
   - **M2**: 2×2 매트릭스 결과 통합 + `Fraction` CUSUM 적용 그래프 생성.
   - **M3**: 바탕 리드 하에 논문 본문 초고(8~10쪽, LaTeX/arXiv 포맷) 공동 집필 및 3마을 교차 검증.
