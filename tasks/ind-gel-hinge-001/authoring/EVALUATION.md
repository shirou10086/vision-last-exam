# Evaluation on the released inputs

Each row is one independent attempt. Full trials used the exact task instructions and a clean copy of the public assets. An isolated, non-root Python tool loop provided NumPy, SciPy, OpenCV, Pillow and an image viewer. The container ran with Docker network mode none, no host mounts, no network tools and web_search=0. Only the driver could call the model endpoint. The model could neither read the verifier and ground truth nor obtain scoring feedback. It could write files and inspect its own output.

Full runs used a 40-round tool budget and a 2,700-second limit checked at the start of each round. Each Python call had 90 seconds. Trials ran with two CPUs and 3 GiB of memory. The driver scored the last answer file on disk. A missing file received zero. A two-round warning requested submission before the limit. Max and xhigh indicate requested reasoning effort. Text controls had no assets. Metadata controls had all auxiliary text files and an inventory of file names and byte sizes. Both were asked for a best guess within eight rounds. The unchanged verifier scored all conditions. Incorrect indices are zero-based. The binary reward covers a single coupled experiment. It is not an estimate of population accuracy.

In the earlier experiment with individually paired calibration labels, 4 of the 5 attempts passed. Errors in degrees and millimetres were (3.141, 0.508) for GPT-6.2 Astra Max, (3.933, 0.802) for GPT-6.3 Astra xhigh, (3.797, 1.391) for DeepSeek 1214 and (7.084, 1.541) for GLM 5.4. Kimi missed the angular tolerance (13.254, 2.448). These attempts used the same images, test pairs, switch bits, geometry and scoring tolerances. They are excluded from the table. The released task withholds the within-packet association. The switches refer to a virtual hinge. The independent measurements used to calculate them are the synchronized six-axis wrenches. Only the two geometric errors are scored. The 800 bits are observations. GLM submitted the z axis through the origin. Kimi passed the orientation check and missed the closest point. DeepSeek encountered an array indexing error on the final round and wrote no answer. This is an execution failure and gives no estimate of the angular error.

Full-input attempts passed 2/5 under the official verifier. Among the 4 files accepted for numerical scoring, 2 passed. The controls are excluded from both denominators.

| Model and condition | Reward | Component results |
| --- | ---: | --- |
| GPT-6.2 Astra Max | 1 | 2/2 checks. Angle 3.073°. Distance 0.473 mm. |
| GPT-6.3 Astra xhigh | 1 | 2/2 checks. Angle 2.680°. Distance 0.936 mm. |
| DeepSeek V4.1 Flash 1214 Max | 0 | No answer file. Reached round limit. |
| GLM 5.4 Max | 0 | 0/2 checks. Angle 62.095°. Distance 8.565 mm. |
| Kimi K3.1 Pro Max | 0 | 1/2 checks. Angle 7.330°. Distance 7.990 mm. |
| GPT-6.3 Astra xhigh, text | 0 | 0/2 checks. Angle 89.697°. Distance 7.950 mm. |
| GPT-6.3 Astra xhigh, metadata | 0 | 0/2 checks. Angle 84.630°. Distance 7.216 mm. |

## Validation

Harbor 1.4 task schema, Harbor CLI 0.31.0. The repository validator passed. Oracle scored 1 and Nop scored 0. The nine official robustness probes passed, including strict nonfinite, duplicate-key and extreme-value tests. No human trial data are included.

## Submitted predictions

### GPT-6.2 Astra Max

Returned model ID `gpt-6.2-astra`. 17 rounds. 20 Python and 4 image calls. Status completed.

```json
{"direction": [-0.30801254084835333, -0.8075134584382072, -0.5030410411897893], "point_mm": [4.752152183709857, 2.2812844970364656, -6.571810512054516]}
```

### GPT-6.3 Astra xhigh

Returned model ID `gpt-6.3-astra`. 40 rounds. 33 Python and 9 image calls. Status turn limit.

```json
{"direction": [0.25605928458736743, 0.8241908222655889, 0.5051169481117991], "point_mm": [4.601416335763458, 3.1345588307386323, -7.447206056404115]}
```

### DeepSeek V4.1 Flash 1214 Max

Returned model ID `deepseek-v4-1-flash-261214`. 40 rounds. 36 Python and 4 image calls. Status turn limit without answer.

No valid answer was available.

### GLM 5.4 Max

Returned model ID `glm-5-4-261123`. 40 rounds. 37 Python and 3 image calls. Status turn limit.

```json
{"direction": [0.0, 0.0, 1.0], "point_mm": [0.0, 0.0, 0.0]}
```

### Kimi K3.1 Pro Max

Returned model ID `kimi-k3-1-pro-261024`. 34 rounds. 32 Python and 2 image calls. Status completed.

```json
{"direction": [0.3084553336783206, 0.7630460542885595, 0.567992980731326], "point_mm": [0.41421208211877614, 0.13144449836268157, -0.4015263208771974]}
```

### GPT-6.3 Astra xhigh, text

Returned model ID `gpt-6.3-astra`. 2 rounds. 1 Python and 0 image calls. Status completed.

```json
{"direction": [0.4, -0.55, 0.7331439149307589], "point_mm": [7.15, 5.2, 0.0]}
```

### GPT-6.3 Astra xhigh, metadata

Returned model ID `gpt-6.3-astra`. 8 rounds. 8 Python and 0 image calls. Status turn limit.

```json
{"direction": [0.46704250280172044, -0.4650423207768737, 0.7520684413423849], "point_mm": [2.111219521003751, -3.5279338824251316, -3.4925914516441994]}
```
