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

## Motion and layered visibility follow-up

Add train_quest3/clip-000006.tar as 6.tar and GLBs for 7, 9, 28, 30 and 31. The second recording is P0002_273c2819. Both recordings feature the same participant. Each prompt groups five scenarios. Each group gets one call, with ID and time graded together per scenario. Use the same environment as above.

    python "$D/challenge.py"
    python "$D/evaluate.py" impact0 impact6 spin0 spin6 freeze0 freeze6 freeze0b freeze6b exposure0 exposure6 brake0 brake6 reveal0 reveal6 peak0 peak6
    python "$D/score.py" challenge

Open challenge.html. All diagrams use real HOT3D frame-zero geometry or masks with synthetic motion. The context photos are optional for solving them. These trials measure geometric reasoning with clean diagrams. They do not establish egocentric perception difficulty or human performance.

* Impact uses continuous separating axes under relative translation. Spin adds signed turns about moving centers. Spin scenarios exclude matching first pairs under pure translation whenever a translation collision exists.
* Freeze maximizes the delay to the first collision. Its b batches limit each winning ID to two occurrences per group and exclude solutions at or above 95 ticks. Exposure minimizes the number of ticks with any collision, counting simultaneous events once. The best intervention must beat the runner-up by at least 15 ticks. Objects follow prescribed trajectories even through overlaps.
* Rotating trials check ticks 1–100 using a 10 mm² overlap threshold. OpenCV uses millimeter coordinates to avoid missing small intersections. Earlier meter-scale rotation trials were invalidated. The original translation pilot also had one missing blocker, corrected without changing its score.
* Reveal uses a target and two independently aligned blockers. Peak varies both blockers over time and asks when removing one reveals most of the target. These are synthetic image-plane transformations.
* The numerical tolerance is 10 ticks or 10 percentage points. IDs must match exactly. Results are exploratory, with correlated items and adaptive task design.
* Brake chooses one object and one stopping tick among five per object, then minimizes the union of overlap ticks. The winning stop is the earliest in 9/10 cases. Do not treat the 25 choices as equally likely.

| Astra low | Correct items |
| --- | ---: |
| Impact | 10/10 |
| Spin | 8/10 |
| Freeze including b | 17/20 |
| Exposure | 6/10 |
| Brake | 5/10 |
| Reveal | 10/10 |
| Peak | 9/10 |

For Brake, Astra identified the correct object and stop tick in 9/10 cases. Four of those failed on duration. The answer distribution needs rebalancing before testing action selection. A separate Shapely check on the unrounded polygons agreed on the rotating scenarios. With rounded drawing coordinates the Brake winners stayed the same and counts changed by at most six ticks. This tests geometry, not human solvability.
