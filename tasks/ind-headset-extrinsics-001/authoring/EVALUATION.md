# Evaluation on the released inputs

Each row is one independent attempt. Full trials used the exact task instructions and a clean copy of the public assets. An isolated, non-root Python tool loop provided NumPy, SciPy, OpenCV, Pillow and an image viewer. The container ran with Docker network mode none, no host mounts, no network tools and web_search=0. Only the driver could call the model endpoint. The model could neither read the verifier and ground truth nor obtain scoring feedback. It could write files and inspect its own output.

Full runs used a 40-round tool budget and a 2,700-second limit checked at the start of each round. Each Python call had 90 seconds. Trials ran with two CPUs and 3 GiB of memory. The driver scored the last answer file on disk. A missing file received zero. A two-round warning requested submission before the limit. Max and xhigh indicate requested reasoning effort. Text controls had no assets. Metadata controls had all auxiliary text files and an inventory of file names and byte sizes. Both were asked for a best guess within eight rounds. The unchanged verifier scored all conditions. Incorrect indices are zero-based. The binary reward covers a single coupled experiment. It is not an estimate of population accuracy.

Earlier exploratory versions supplied the lens. The ordered version scored 1 with GPT-6.3 Astra xhigh (1.836 mm, 0.106°). With shuffled images and known optics both GPT-6.3 Astra xhigh and GPT-6.2 Astra Max recovered 32/32 slots and passed at 2.061 and 2.304 mm. The present task keeps the same photographs and requests a full optical calibration. Those earlier scores are excluded from the table. Two earlier Kimi runs were interrupted after round 39. Neither received a model score. The completed Kimi attempt ended voluntarily at round 23 without submitting a file. GLM assigned one image correctly and submitted a zero centre with an identity quaternion. DeepSeek shortlisted phases 5 and 6, missing the true phase, before its final script raised an ambiguous-array truth-value error and wrote no file.

Full-input attempts passed 2/5 under the official verifier. Among the 3 files accepted for numerical scoring, 2 passed. The controls are excluded from both denominators.

| Model and condition | Reward | Component results |
| --- | ---: | --- |
| GPT-6.2 Astra Max | 1 | 32/32 slots. Phase 7. Lens 6/6, errors [0.139, 0.184, 0.294, 0.352, 0.005, 0.37] px. Centre 1.164 mm. Angle 0.1345°. |
| GPT-6.3 Astra xhigh | 1 | 32/32 slots. Phase 7. Lens 6/6, errors [0.205, 0.167, 0.352, 0.437, 0.179, 0.236] px. Centre 0.534 mm. Angle 0.1240°. |
| DeepSeek V4.1 Flash 1214 Max | 0 | No answer file. Reached round limit. |
| GLM 5.4 Max | 0 | 1/32 slots, missed [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31]. Phase 0. Lens 4/6, errors [1.605, 2.577, 1.732, 0.857, 5.259, 18.164] px. Centre 135.688 mm. Angle 126.5190°. |
| Kimi K3.1 Pro Max | 0 | No answer file. Agent stopped early. |
| GPT-6.3 Astra xhigh, text | 0 | 2/32 slots, missed [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30]. Phase 7. Lens 5/6, errors [1.105, 2.077, 0.468, 2.743, 2.041, 5.064] px. Centre 140.122 mm. Angle 140.0760°. |
| GPT-6.3 Astra xhigh, metadata | 0 | 2/32 slots, missed [0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 23, 24, 25, 26, 27, 28, 29, 30, 31]. Phase 7. Lens 4/6, errors [1.105, 2.077, 1.182, 0.377, 5.559, 18.454] px. Centre 117.149 mm. Angle 19.1078°. |

## Validation

Harbor 1.4 task schema, Harbor CLI 0.31.0. The repository validator passed. Oracle scored 1 and Nop scored 0. The nine official robustness probes passed, including strict nonfinite, duplicate-key and extreme-value tests. No human trial data are included.

## Submitted predictions

### GPT-6.2 Astra Max

Returned model ID `gpt-6.2-astra`. 18 rounds. 20 Python and 2 image calls. Status completed.

```json
{"lens_px": [638.533360560493, 509.2384637722588, 177.26210993631815, 356.89435945717617, 530.7364633895747, 607.0659445863605], "order": [10, 23, 11, 9, 20, 16, 1, 19, 31, 25, 15, 3, 22, 29, 8, 4, 14, 21, 28, 24, 6, 18, 7, 30, 2, 0, 5, 12, 26, 13, 17, 27], "phase": 7, "center_mm": [27.53850805573739, -128.72543912814842, -30.324907260631086], "quaternion_wxyz": [-0.4489259565830945, 0.4006385444138372, -0.5575529904135731, 0.5719168690612276]}
```

### GPT-6.3 Astra xhigh

Returned model ID `gpt-6.3-astra`. 40 rounds. 32 Python and 10 image calls. Status completed.

```json
{"lens_px": [638.6, 509.59, 177.32, 356.98, 530.92, 607.2], "order": [10, 23, 11, 9, 20, 16, 1, 19, 31, 25, 15, 3, 22, 29, 8, 4, 14, 21, 28, 24, 6, 18, 7, 30, 2, 0, 5, 12, 26, 13, 17, 27], "phase": 7, "center_mm": [26.6, -128.9, -31.04], "quaternion_wxyz": [0.44907174926240356, -0.40050384538095185, 0.5577408763686417, -0.5717135197605662]}
```

### DeepSeek V4.1 Flash 1214 Max

Returned model ID `deepseek-v4-1-flash-261214`. 40 rounds. 32 Python and 11 image calls. Status turn limit without answer.

No valid answer was available.

### GLM 5.4 Max

Returned model ID `glm-5-4-261123`. 40 rounds. 37 Python and 4 image calls. Status turn limit.

```json
{"lens_px": [640.0, 512.0, 178.7, 357.4, 536.0, 625.6], "order": [0, 2, 5, 12, 13, 17, 26, 27, 4, 8, 10, 16, 20, 23, 29, 31, 1, 6, 7, 9, 14, 18, 22, 25, 3, 11, 15, 19, 21, 24, 28, 30], "phase": 0, "center_mm": [0.0, 0.0, 0.0], "quaternion_wxyz": [1.0, 0.0, 0.0, 0.0]}
```

### Kimi K3.1 Pro Max

Returned model ID `kimi-k3-1-pro-261024`. 23 rounds. 17 Python and 6 image calls. Status completed without answer.

No valid answer was available.

### GPT-6.3 Astra xhigh, text

Returned model ID `gpt-6.3-astra`. 3 rounds. 2 Python and 0 image calls. Status completed.

```json
{"lens_px": [639.5, 511.5, 176.5, 353.8, 528.7, 612.5], "order": [30, 17, 20, 23, 25, 1, 7, 31, 28, 11, 2, 5, 9, 18, 13, 3, 10, 21, 19, 8, 15, 22, 6, 29, 14, 4, 0, 26, 12, 24, 16, 27], "phase": 7, "center_mm": [-44, -12, -60], "quaternion_wxyz": [0.11425270917893013, 0.9847976494569964, -0.09252001964237028, -0.09252001964237026]}
```

### GPT-6.3 Astra xhigh, metadata

Returned model ID `gpt-6.3-astra`. 8 rounds. 8 Python and 0 image calls. Status turn limit.

```json
{"lens_px": [639.5, 511.5, 178.15, 356.92, 536.3, 625.89], "order": [17, 29, 26, 16, 27, 6, 14, 2, 31, 13, 9, 23, 21, 30, 24, 18, 15, 19, 5, 1, 12, 22, 7, 11, 10, 20, 4, 3, 8, 28, 25, 0], "phase": 7, "center_mm": [16.0, -15.0, -8.0], "quaternion_wxyz": [-0.337402195, 0.486740188, -0.62141754, 0.512917137]}
```
