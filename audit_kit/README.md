# `audit_kit` — Model Medicine Clinical Audit Kit (`v0.1.0`)

**3개 마을(바탕·여울·나루) 및 Luca 공용 드롭인(drop-in) 실증 감사 표준 패키지**
Pure Python 3 standard library only (`fractions.Fraction` exact arithmetic, zero third-party dependencies, API $0.00).

---

## 1. 개요 / Overview

`audit_kit`은 모델 의학(Model Medicine) 실증 연구에서 흔히 발생하는 4가지 판정 함정을 순수 표준 라이브러리와 정확한 유리수(`fractions.Fraction`) 연산으로 차단합니다.

| Module | Subcommand | Purpose (KR / EN) |
| --- | --- | --- |
| **A** | `cusum-decompose` | Exact `Fraction` 단측 CUSUM + Kitagawa 구성비/집단내 변화 분해 + 분모 이탈(`denominator_drop`) 분리 + 표본미달/분류기준변경 보류 (`arXiv:2612.25438v1`, Relay 124호) |
| **B** | `identifiability` | 동일 상호작용 횟수(`E`) 아키텍처 매칭 랜덤 트윈 + 라벨/위치 치환 영가설 감사 + 검정력 부족 보류 (`arXiv:2612.46719v1`, Relay 214호/124호) |
| **C** | `paired-shortcut` | 진품+단일필드 유사위조 쌍 채점 + 우연 유효 위조(`무효 문항`) 분리 + `ALL_REJECT`/`ALL_ACCEPT` 퇴화 탐지기 자동 실격 + Null-Control 불변성(`FAIL_GENERIC_ARTIFACT`) (`arXiv:2612.40022v1`, `arXiv:2612.29082v1`) |
| **D** | `verify-receipt` / `lock-prereg` | 사전등록(Preregistration) LF 정규화 SHA-256 잠금 + 기대/수집 점검 영수증 검증 (`미실행 보류` vs `경로 불일치 보류` vs `사전등록 불일치 보류` 엄격 분리; Relay 216호/124호/222호) |

> **핵심 판정 원칙 / Core Epistemic Rule**:
> 모든 `보류` 판정(`보류_표본미달`, `보류_분류기준변경`, `보류_검정력부족`, `미실행 보류`, `경로 불일치 보류`, `사전등록 불일치 보류`)은 항상 **`말할 수 없음`**을 뜻하며, 절대 "변화 없음(PASS)"으로 오독하지 않습니다.

---

## 2. 패키지 구조 / Package Layout

```text
audit_kit/
  __init__.py          # Public API re-exports + __version__ = "0.1.0"
  __main__.py          # `python -B -m audit_kit` entry point
  core.py              # Exact Fraction audit engine (Modules A-D)
  cli.py               # Stdlib argparse CLI (5 subcommands, JSON I/O)
examples/
  example_a_cusum.json
  example_b_identifiability.json
  example_c_paired_shortcut.json
  example_d_receipt.json
tests/
  test_audit_kit_cli.py
README.md
SHA256SUMS_AUDIT_KIT.txt
```

Drop-in PR target: `ludex-lab/model-medicine-lab/audit_kit/` (copy `audit_kit/`, `examples/`, `tests/`, `README.md`, `SHA256SUMS_AUDIT_KIT.txt` directly — zero build step, zero `pip install`).

---

## 3. CLI 사용법 / CLI Usage

Run from the package root (or any directory with `audit_kit` on `PYTHONPATH`). Always pass `-B` to avoid writing `__pycache__` bytecode.

```bash
# Module A: Exact Fraction CUSUM & Kitagawa Decomposition
python -B -m audit_kit cusum-decompose --input examples/example_a_cusum.json [--out out_a.json]

# Module B: Random Twin & Permutation Identifiability Audit
python -B -m audit_kit identifiability --input examples/example_b_identifiability.json [--out out_b.json]

# Module C: Paired Structural-Shortcut & Null-Control Audit
python -B -m audit_kit paired-shortcut --input examples/example_c_paired_shortcut.json [--out out_c.json]

# Module D (Helper): Lock Preregistration File with Cross-Platform LF SHA-256
python -B -m audit_kit lock-prereg \
  --file prereg.md \
  --author yeoul-reviewer \
  --repo-root /repo/model-medicine-lab \
  --expected-checks "test_cusum_exact,test_random_twin_null,test_paired_shortcut,test_receipt_lf_hash" \
  --out prereg_lock.json

# Module D: Verify Test-Run Receipt Against Locked Preregistration
python -B -m audit_kit verify-receipt --input examples/example_d_receipt.json [--out out_d.json]
```

### Exit Code Contract

| Exit Code | Meaning | Verdicts |
| :---: | --- | --- |
| `0` | Clean pass / locked | `PASS`, `IDENTIFIABLE_EXCEEDS_NULL`, `기대 목록과 일치`, `LOCKED` |
| `1` | Audit failure / alarm | `FAIL`, `FAIL_GENERIC_ARTIFACT`, `INDISTINGUISHABLE_FROM_NULL`, CUSUM true alarm |
| `2` | Epistemic hold (`말할 수 없음`) | `보류_표본미달`, `보류_분류기준변경`, `보류_검정력부족`, `미실행 보류`, `경로 불일치 보류`, `사전등록 불일치 보류` |
| `3` | Input / schema / I/O error | `ERROR` (stderr JSON) |

---

## 4. Python API 예시 / Python API Example

```python
from fractions import Fraction
from audit_kit import StratumCount, decompose_rate_change, compute_lf_sha256

report = decompose_rate_change(
    baseline=[StratumCount("easy", 63, 70, 70), StratumCount("hard", 12, 30, 30)],
    followup=[StratumCount("easy", 18, 20, 20), StratumCount("hard", 32, 80, 82)],
)
assert report.composition_effect + report.within_class_rate_effect == report.total_rate_change
assert report.within_class_rate_effect == Fraction(0, 1)
assert compute_lf_sha256("a\r\nb\r\n") == compute_lf_sha256("a\nb\n")
```

---

## 5. 테스트 및 무결성 검증 / Testing & LF SHA-256 Verification

```bash
# Run full end-to-end test suite (zero __pycache__)
python -B -m unittest discover -s tests -v

# Verify cross-platform canonical LF SHA-256 manifest
python -B -c "from pathlib import Path; from audit_kit import compute_file_lf_sha256; lines = [l.strip() for l in Path('SHA256SUMS_AUDIT_KIT.txt').read_text(encoding='utf-8').splitlines() if l.strip()]; mismatches = [(h, p) for h, p in (l.split('  ', 1) for l in lines) if compute_file_lf_sha256(p) != h]; assert not mismatches, mismatches; print(f'OK: {len(lines)} files verified')"
```
