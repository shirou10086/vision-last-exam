# Evaluation on the released inputs

Each row is one independent attempt. The solver received the exact task instructions and a clean copy of the public assets. An isolated, non-root Python tool loop provided NumPy, SciPy, OpenCV, Pillow and an image viewer. The container ran with Docker network mode none, no host mounts, no network tools and web_search=0. Only the driver could call the model endpoint. The model could neither read the verifier and ground truth nor obtain scoring feedback. It could write files and inspect its own output.

Full runs had 40 tool rounds and 2,700 seconds. The driver accepted only the final answer file, including files written before a round limit. Max and xhigh indicate requested reasoning effort. Text controls had no assets. Metadata controls had all auxiliary text files and an inventory of file names and byte sizes. Both were asked for a best guess within eight rounds. The unchanged verifier scored all conditions. Incorrect indices are zero-based. The binary reward covers a single coupled experiment. It is not an estimate of population accuracy.

The switches refer to a virtual hinge. The independent measurements used to calculate them are the synchronized six-axis wrenches. Only the two geometric errors are scored. The 800 bits are observations.

| Model and condition | Reward | Component results |
| --- | ---: | --- |
| GPT-6.2 Astra Max | 1 | 2/2 checks. Angle 3.141°. Distance 0.508 mm. |
| GPT-6.3 Astra xhigh | 1 | 2/2 checks. Angle 3.933°. Distance 0.802 mm. |
| GPT-6.3 Astra xhigh, text | 0 | 0/2 checks. Angle 89.030°. Distance 7.406 mm. |
| GPT-6.3 Astra xhigh, metadata | 0 | 0/2 checks. Angle 84.097°. Distance 7.102 mm. |

## Validation

Harbor 1.4 task schema, Harbor CLI 0.31.0. The repository validator passed. Oracle scored 1 and Nop scored 0. The nine official robustness probes passed, including strict nonfinite, duplicate-key and extreme-value tests. No human trial data are included.

## Submitted predictions

### GPT-6.2 Astra Max

Returned model ID `gpt-6.2-astra`. 20 rounds. 17 Python and 6 image calls. Status completed.

```json
{"direction": [0.2503361327906681, 0.8224827393392012, 0.5107386455991915], "point_mm": [4.391407299500224, 2.7584180716820885, -6.5945257946049]}
```

### GPT-6.3 Astra xhigh

Returned model ID `gpt-6.3-astra`. 40 rounds. 32 Python and 8 image calls. Status turn limit.

```json
{"direction": [0.252, 0.8129397271630905, 0.525], "point_mm": [4.3535158656233115, 2.6355000000000004, -6.1706450458579045]}
```

### GPT-6.3 Astra xhigh, text

Returned model ID `gpt-6.3-astra`. 2 rounds. 1 Python and 0 image calls. Status completed.

```json
{"direction": [0.42, -0.56, 0.714142842854285], "point_mm": [6.0, 4.5, 1.5857156540161843e-16]}
```

### GPT-6.3 Astra xhigh, metadata

Returned model ID `gpt-6.3-astra`. 8 rounds. 8 Python and 0 image calls. Status turn limit.

```json
{"direction": [0.4524847264035067, -0.45682598701362326, 0.7658770070713526], "point_mm": [2.723075146705686, -3.8056228248562416, -3.8787655047373377]}
```
