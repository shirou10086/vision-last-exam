# HOT3D spatial pilots

Authoring experiments only. No Harbor task or upstream submission. Keep generated files outside the checkout. The generator contains privileged information and must never be supplied to an agent taking the test.

## Local reproduction

Use Python 3.11 and a separate working directory. Set D to the absolute path of this directory in the checkout.

    python -m pip install numpy==2.4.6 scipy==1.17.1 trimesh==5.2.6 opencv-python-headless==5.1.0.95
    python "$D/draft.py"
    python -m unittest discover -s "$D"

Before generation, obtain [HOT3D](https://huggingface.co/datasets/bop-benchmark/hot3d) from Meta Platforms Technologies, LLC under its [dataset agreement](https://huggingface.co/datasets/bop-benchmark/hot3d/blob/main/hot3d_dataset_license_agreement.pdf). Respect attribution, share-alike and object model restrictions. Place train_quest3/clip-00000N.tar at N.tar for N in 0, 1, 2 and object_models/obj_XXXXXX.glb at models/K.glb for K in 4, 13, 15, 19, 23, 33 (six-digit source IDs). No hand annotations required.

For an authorized streaming Responses endpoint, set RESPONSES_URL (full endpoint), MODEL and API_KEY in the environment. Evaluation sends the prompt and numbered PNGs in order, high detail, low reasoning effort, no tools. Use a fresh directory per trial to avoid stale predictions.

    python "$D/evaluate.py" visibility constraints shape
    python "$D/score.py"

Open review.html locally. Alternatively supply spatial/NAME/prediction.json containing a model string and an answer string with the raw JSON response. Scoring requires every item correct for a full pass.

## Single exploratory run

Three adjacent clips from one Quest 3 recording (P0002_210fc0da). GPT-6.3 Astra low, one call per final prompt. These correlated observations cannot estimate benchmark accuracy.

| Pilot | Correct | Ground truth and caveats |
| --- | --- | --- |
| Counterfactual visibility | 2/4 | Full silhouette intersection divided by rear silhouette area after checking disjoint camera depth ranges. Pair-only projected area, ignoring hands. Tolerance ±10 percentage points. Mean absolute error 9.61 points. |
| Translation constraints | 4/5 | Positive-area intersection with the convex hull of the start and end footprints on the XZ plane. Exact sorted blocker lists. The graph has a cycle, so clearing everything by these moves alone is infeasible. No clearing order is scored. |
| Hidden shape | 0/1 | Match one of 25 bowl width and bend variants. Original ranked first by mean projected mask IoU across four poses (0.9400), predicted candidate second (0.9273). This check uses privileged calibration and masks. |

The earlier symmetric shape grid scored 1/1. Both correct parameters were medians. We changed spacing and shuffle after seeing that result, so the revised trial is exploratory. Uniform guessing gives 4% on this sheet. An image-free prior could do better. Before submission, test independent scenes, human solvability and shortcuts, particularly the near-tie in shape and ambiguity of occluded extents.
