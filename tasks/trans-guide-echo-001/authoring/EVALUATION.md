# Evaluation on the released inputs

Each row is one independent attempt. Full trials used the exact task instructions and a clean copy of the public assets. An isolated, non-root Python tool loop provided NumPy, SciPy, OpenCV, Pillow and an image viewer. The container ran with Docker network mode none, no host mounts, no network tools and web_search=0. Only the driver could call the model endpoint. The model could neither read the verifier and ground truth nor obtain scoring feedback. It could write files and inspect its own output.

Full runs used a 40-round tool budget and a 2,700-second limit checked at the start of each round. Each Python call had 90 seconds. Trials ran with two CPUs and 3 GiB of memory. The driver scored the last answer file on disk. A missing file received zero. A two-round warning requested submission before the limit. Max and xhigh indicate requested reasoning effort. Text controls had no assets. Metadata controls had all auxiliary text files and an inventory of file names and byte sizes. Both were asked for a best guess within eight rounds. The unchanged verifier scored all conditions. Incorrect indices are zero-based. The binary reward covers a single coupled experiment. It is not an estimate of population accuracy.

An earlier task supplied the channel correspondence. GPT-6.3 Astra xhigh passed its five scalar checks (2.84 days, offsets 1.35, −0.06 and 0.90 days and roll −62.5 millionths of a pixel). An intermediate trial without a scored registration was stopped after a drift control passed the scalar conditions with five incorrect channel matches. Neither is pooled with this version. Earlier Kimi and DeepSeek streams stopped at incomplete responses after rounds 38 and 39 respectively. Those interrupted trials are excluded. DeepSeek encountered an incompatible array shape in its final coordinate transformation and wrote no file. Kimi and GLM each assigned one of twelve fields correctly. In the table, the four time errors are period followed by three circular phase errors.

Full-input attempts passed 2/5 under the official verifier. Among the 4 files accepted for numerical scoring, 2 passed. The controls are excluded from both denominators. The driver repeated an identical request within the same round after an incomplete stream (count 1). No partial tool call was executed.

| Model and condition | Reward | Component results |
| --- | ---: | --- |
| GPT-6.2 Astra Max | 1 | 12/12 fields. 5/5 numerical checks. Errors [0.01494, 0.03003, 0.11441, 0.3376] days and 11.089 millionths of a pixel. |
| GPT-6.3 Astra xhigh | 1 | 12/12 fields. 5/5 numerical checks. Errors [0.01494, 0.01397, 0.02741, 0.1806] days and 4.489 millionths of a pixel. |
| DeepSeek V4.1 Flash 1214 Max | 0 | No answer file. Reached round limit. |
| GLM 5.4 Max | 0 | 1/12 fields, missed [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11]. 1/5 numerical checks. Errors [0.76846, 1.37397, 0.06259, 0.7094] days and 54.511 millionths of a pixel. |
| Kimi K3.1 Pro Max | 0 | 1/12 fields, missed [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]. 0/5 numerical checks. Errors [0.7807, 1.24099, 0.51459, 1.18297] days and 99945.489 millionths of a pixel. |
| GPT-6.3 Astra xhigh, text | 0 | 2/12 fields, missed [0, 1, 2, 3, 5, 6, 7, 9, 10, 11]. 3/5 numerical checks. Errors [0.26594, 0.55009, 0.06259, 0.1906] days and 7.489 millionths of a pixel. |
| GPT-6.3 Astra xhigh, metadata | 0 | 0/12 fields, missed [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]. 2/5 numerical checks. Errors [1.12406, 0.85009, 0.06259, 0.1094] days and 71.489 millionths of a pixel. |

## Validation

Harbor 1.4 task schema, Harbor CLI 0.31.0. The repository validator passed. Oracle scored 1 and Nop scored 0. The nine official robustness probes passed, including strict nonfinite, duplicate-key and extreme-value tests. No human trial data are included.

## Submitted predictions

### GPT-6.2 Astra Max

Returned model ID `gpt-6.2-astra`. 19 rounds. 21 Python and 3 image calls. Status completed.

```json
{"field_map": [7, 9, 1, 2, 11, 0, 6, 10, 4, 8, 5, 3], "period_days": 2.839, "peak_offsets_days": [1.404, -0.177, 1.047], "roll_micro_px": -65.6}
```

### GPT-6.3 Astra xhigh

Returned model ID `gpt-6.3-astra`. 40 rounds. 35 Python and 4 image calls. Status completed.

```json
{"field_map": [7, 9, 1, 2, 11, 0, 6, 10, 4, 8, 5, 3], "period_days": 2.839, "peak_offsets_days": [1.36, -0.09, 0.89], "roll_micro_px": -59.0}
```

### DeepSeek V4.1 Flash 1214 Max

Returned model ID `deepseek-v4-1-flash-261214`. 40 rounds. 38 Python and 2 image calls. Status turn limit without answer.

No valid answer was available.

### GLM 5.4 Max

Returned model ID `glm-5-4-261123`. 40 rounds. 37 Python and 3 image calls. Status turn limit.

```json
{"field_map": [3, 8, 10, 6, 0, 1, 11, 2, 4, 7, 9, 5], "period_days": 2.0556, "peak_offsets_days": [0.0, 0.0, 0.0], "roll_micro_px": 0.0}
```

### Kimi K3.1 Pro Max

Returned model ID `kimi-k3-1-pro-261024`. 40 rounds. 36 Python and 4 image calls. Status turn limit.

```json
{"field_map": [7, 11, 10, 3, 4, 6, 8, 1, 2, 5, 0, 9], "period_days": 2.04336, "peak_offsets_days": [-0.2091, 0.452, -0.9317], "roll_micro_px": -100000.0}
```

### GPT-6.3 Astra xhigh, text

Returned model ID `gpt-6.3-astra`. 8 rounds. 7 Python and 0 image calls. Status completed.

```json
{"field_map": [0, 7, 6, 9, 11, 3, 5, 2, 4, 10, 1, 8], "period_days": 3.09, "peak_offsets_days": [-0.9, 0.0, 0.9], "roll_micro_px": -62.0}
```

### GPT-6.3 Astra xhigh, metadata

Returned model ID `gpt-6.3-astra`. 8 rounds. 7 Python and 0 image calls. Status completed.

```json
{"field_map": [6, 3, 5, 0, 4, 11, 8, 9, 10, 2, 7, 1], "period_days": 1.7, "peak_offsets_days": [-0.6, 0.0, 0.6], "roll_micro_px": -126.0}
```
