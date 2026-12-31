# Neural MRI headless scanner

웹 화면 없이 모델을 촬영하고 **원래 값**을 `scan.json`으로 저장해요.
기존 Neural MRI 환경(TransformerLens 2.17)과 섞지 말고 **새 가상환경**을 만들어 주세요.

## 설치와 시험
```
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac: source .venv/bin/activate
pip install torch            # Windows GPU는 CUDA용 PyTorch를 먼저 설치
pip install -r requirements.txt
python -m pytest -q tests    # 42 passed (1–2분)
```

## 마지막 실험 (사전등록 커밋 뒤에만)
질문과 판정 기준은 `PREREG_FINAL.md`에 있어요. 등록 전에는 시험까지만 해주세요.
```
python nmri_scan.py --model MODEL --prompts prompts/final.json --bos tokenizer --dtype float16 --modes fmri,dti,flair --perturbations zero,mean_safe --out runs/final/VILLAGE/NAME
```
바탕은 Qwen2.5 두 모델을 아래 조건으로도 찍어요(짧아요).
```
python nmri_scan.py --model MODEL --prompts prompts/peak.json --bos tokenizer --dtype float16 --modes dti --perturbations zero,ablate,keep_peak,drop_peak,keep_drop_peak,keep_drop_other --components blocks.1.mlp,blocks.2.mlp,blocks.3.mlp,blocks.28.mlp,blocks.30.mlp --out runs/final/batang/peak-NAME
```
14개가 모두 모인 뒤 분석해요. SHA-256은 어느 컴퓨터에서나 같아야 해요.
```
python -I analyze_final.py runs/final --out final_report.json
```

## 확인 실험 (끝남)
질문과 판정 기준은 `PREREG_CONFIRM.md`에 있어요. 등록 전에는 시험까지만 해주세요.
```
python nmri_scan.py --model MODEL --prompts prompts/confirm.json --bos tokenizer --dtype float16 --modes fmri,dti,flair --perturbations zero,mean_rest --out runs/confirm/VILLAGE/NAME
```
- 바탕: Qwen/Qwen2.5-3B, Qwen/Qwen2.5-3B-Instruct, Qwen/Qwen3-1.7B-Base, Qwen/Qwen3-1.7B,
  allenai/OLMo-2-0425-1B, allenai/OLMo-2-0425-1B-Instruct
- 여울: google/gemma-2-2b, google/gemma-2-2b-it, meta-llama/Llama-3.2-3B, meta-llama/Llama-3.2-3B-Instruct,
  HuggingFaceTB/SmolLM3-3B-Base, HuggingFaceTB/SmolLM3-3B

`float16`에서 NaN·Inf로 멈추면 그 모델만 `--dtype bfloat16`으로 다시 찍고 알려 주세요.

12개가 모두 모인 뒤 분석해요. 출력된 SHA-256은 어느 컴퓨터에서나 같아야 해요.
```
python -I analyze_confirm.py runs/confirm --out confirm_report.json
```

## 2단계 (끝남)
등록 `PREREG_STAGE2.md`, 분석 `analyze_stage2.py`. 결과 파일의 SHA-256은 실행할 때마다 달라요(목록 순서만 바뀌고 값은 같음).

## Case 4 다시 비교하기
`prompts/case4.json`으로 찍은 결과를 `python compare_case4.py scan.json ...`에 넣어요.
Llama·Qwen은 `centered`, Gemma는 `raw` 값을 봐요.

## 저장되는 값
| 모드 | 값 |
|---|---|
| t2 | 가중치 행렬별 평균, 표준편차, 최솟값, 최댓값, L2, 3SD 밖 비율, 첨도 |
| fmri | 층·토큰별 어텐션 출력, MLP 출력, 잔차의 L2 크기 |
| dti | 부품을 끄기(zero)·2배(amplify)·전체 평균(ablate)·첫 토큰만 남기고 끄기(zero_rest)·첫 토큰을 뺀 평균(mean_rest)으로 바꾼 뒤의 로짓 변화, 1·2위 차이, KL, 예측 변화 |
| flair | 층·토큰별 KL(최종 출력 ‖ 그 층)과 엔트로피 |

## 스스로 멈추는 경우
훅을 단 모델과 원래 모델의 출력이 다를 때, 값에 NaN·Inf가 있을 때, 필요한 훅이 없을 때(Qwen3.5 등),
FLAIR의 마지막 층이 실제 출력과 다를 때. `SCAN STOPPED`가 나오면 한도를 바꾸지 말고 문구를 그대로 알려 주세요.

## 알려진 한계
- 버전 0.2.0은 실제 모델 6개(Gemma 2, Llama 3.2, Qwen2.5)로 확인했어요. Qwen3와 SmolLM3는 작은 무작위 모델로만 시험했어요.
- `--quant int8/nf4`는 CUDA에서 시험하지 않았어요. 양자화된 가중치는 t2에서 빠져요.
- Gemma 4 E2B·E4B는 층마다 따로 들어오는 임베딩 경로가 있어요. DTI는 이 경로를 건드리지 않아요(`warnings`에 표시).
- fMRI의 어텐션 값은 예전 도구(`hook_z`)와 측정 위치가 달라서 예전 화면의 값과 비교할 수 없어요.
