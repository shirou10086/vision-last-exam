# Evaluation on the released inputs

Each row is one independent attempt. Full trials used the exact task instructions and a clean copy of the public assets. An isolated, non-root Python tool loop provided NumPy, SciPy, OpenCV, Pillow and an image viewer. The container ran with Docker network mode none, no host mounts, no network tools and web_search=0. Only the driver could call the model endpoint. The model could neither read the verifier and ground truth nor obtain scoring feedback. It could write files and inspect its own output.

Full runs used a 40-round tool budget and a 2,700-second limit checked at the start of each round. Each Python call had 90 seconds. Trials ran with two CPUs and 3 GiB of memory. The driver accepted only the final answer file, including files written before a round limit. Max and xhigh indicate requested reasoning effort. Text controls had no assets. Metadata controls had all auxiliary text files and an inventory of file names and byte sizes. Both were asked for a best guess within eight rounds. The unchanged verifier scored all conditions. Incorrect indices are zero-based. The binary reward covers a single coupled experiment. It is not an estimate of population accuracy.

In the earlier experiment with individually paired calibration labels, GPT-6.2 Astra Max, GPT-6.3 Astra xhigh and DeepSeek 1214 passed. Kimi missed the angular tolerance. The released task withholds the within-packet association. The switches refer to a virtual hinge. The independent measurements used to calculate them are the synchronized six-axis wrenches. Only the two geometric errors are scored. The 800 bits are observations. DeepSeek encountered an array indexing error on the final round and wrote no answer. This is an execution failure and gives no estimate of the angular error.

| Model and condition | Reward | Component results |
| --- | ---: | --- |
| GPT-6.2 Astra Max | 1 | 2/2 checks. Angle 3.073°. Distance 0.473 mm. |
| DeepSeek V4.1 Flash 1214 Max | 0 | No valid submitted answer |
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

### DeepSeek V4.1 Flash 1214 Max

Returned model ID `deepseek-v4-1-flash-261214`. 40 rounds. 36 Python and 4 image calls. Status turn limit without answer.

No valid answer was available.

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
