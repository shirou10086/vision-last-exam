# HOT3D spatial pilots

Authoring experiments only. No Harbor task or upstream submission. Keep generated files outside the checkout. The generator contains privileged information and must never be supplied to an agent taking the test.

[Six-model results](#compact-pilot-scores) · [Astra Low vs xhigh](#astra-low-vs-xhigh)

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

## Decision-only trials

Use the same clips and models as the follow-up above. Install the additional geometry dependencies before running unit tests.

    python -m pip install shapely==2.2.0 rtree==1.4.1
    python "$D/intervention.py"
    python "$D/hidden.py"
    python "$D/evaluate.py" plan0 plan6 ego0 ego6 order0 order6 sequence0 sequence6 control0 control6 lookahead0 lookahead6 probe0 probe6
    python "$D/score.py" decisions

Open decisions.html locally. Only the IDs matter. An ordered pair earns credit only if both IDs and their order match. A uniform independent guess scores 20% on single selections and 5% on ordered pairs.

### Intervention

The paired conditions reuse the same object poses, planned motions and objectives. Ego presents stereo frames 0, 3 and 5 followed by five left-camera images showing alternative commands projected at table height 0.72 m. Plan supplies metric footprints and arrows. All motion after frame zero is hypothetical. The intervention model uses convex footprints, ignoring vertical separation and physical response.

Search all five single stops (tick 10) or 20 ordered stops (ticks 10 and 40). Minimize the number of ticks where any pair overlaps by at least 10 mm². Reject ambiguous cases where the top two plans differ by fewer than 10 ticks for singles or eight for pairs. Require an improvement of at least 10 ticks over the best single stop. Verify winners after rounding the plan coordinates to pixels. A separate OpenCV check agreed with the Shapely optima on all 20 layouts with synthetic motions.

The mixed set requires a different optimal first action in positions two and four of each group. The separate lookahead set uses a fresh seed and requires this property throughout. Sampling conditions are withheld from the model. Layouts repeat across motions. Selection biases can make some IDs more frequent.

### Hidden geometry

For each of ten objects use five left-camera rays through marked pixels. Rank the span between the first and last mesh intersections along each ray, including air gaps. The longest and shortest must stay separated from competitors under one-pixel horizontal or vertical perturbations by over 1.5 mm and over 4.5% of maximum span. The smallest observed separation was 1.52 mm. Neither sensor accuracy nor human discriminability is guaranteed by this geometric check. An earlier longest-only pilot included marks behind the forearm and was excluded. The scored keyboard crop restricts sampling to exposed keys.

### Astra low results

Each condition uses two calls of five decisions each. Paired scores are correlated. The two recordings come from the same participant and no human baseline has been measured.

| Condition | Metric plan | Ego stereo |
| --- | ---: | ---: |
| Single stop, mixed | 8/10 | 8/10 |
| Ordered stops, mixed | 8/10 | 4/10 |
| Ordered stops, different optimal first action | 8/10 | 3/10 |
| Longest and shortest probe spans | — | 4/10 |

The plan vs ego comparison changes both viewpoint and geometry information. It cannot isolate a causal effect of camera viewpoint. Human review and independent recordings are needed before submission.

## Finite pause experiments

Use the same data, dependencies and model settings as the decision trials. Run from the data directory with D pointing to this directory.

    python "$D/pause.py"
    python "$D/evaluate.py" pause0 pause6 viewpause0 viewpause6 timing0 timing6 viewtiming0 viewtiming6 relay0 relay6 viewrelay0 viewrelay6
    python "$D/evaluate.py" riskpause0 riskpause6 viewriskpause0 viewriskpause6 risktiming0 risktiming6 viewrisktiming0 viewrisktiming6 riskrelay0 riskrelay6 viewriskrelay0 viewriskrelay6
    python "$D/evaluate.py" retime0 retime6 viewretime0 viewretime6
    python "$D/score.py" pauses

Open pauses.html. A 30-tick pause freezes local translation and rotation, then motion resumes without catching up. Each object turns continuously along a two-segment route. Score only the selected action. Pause asks for one ID at tick 10, timing asks for an ID and pause onset, and relay asks for ordered IDs at ticks 10 and 40.

Risk variants minimize the maximum overlap duration under the indicated turns, reversed turns and no turns. They use fresh motion seeds and retain cases where the winner differs from the first ranked nominal solution, with ties broken by action order. Retime is a subsequent timing sample requiring a different onset from every nominal optimum. Standard relay excludes a first action equal to the top single action. The minimum winning margins are 10, 7 and 8 ticks for pause, timing and relay. Rounded plan coordinates must preserve a unique winner. An independent OpenCV check agreed on the optimal actions in all 40 risk and retime items.

These are selected stress tests. The view pairs share scenarios, some motions occur in multiple tasks, and only two source layouts are used. Do not interpret differences between standard and risk scores as a controlled effect of uncertainty. Each score covers two calls of five decisions with GPT-6.3 Astra low. No human baseline is available.

| Variant | Plan | Stereo |
| --- | ---: | ---: |
| Pause | 6/10 | 9/10 |
| Timing | 6/10 | 4/10 |
| Relay | 5/10 | 2/10 |
| Risk pause | 1/10 | 4/10 |
| Risk timing | 5/10 | 4/10 |
| Retime | 6/10 | 3/10 |
| Risk relay | 2/10 | 4/10 |

Pooling the two selected timing batches yields 11/20 on plans and 7/20 on stereo. Keep the two batch scores visible because the sampling filters differ.

## Compact multimodel comparison

Generate the pause and probe groups first. Run the following inside the data directory using the same Python environment.

    python "$D/compact.py"
    groups="viewriskpause0 viewriskpause6 viewriskrelay0 viewriskrelay6 probe0 probe6 viewrisktiming0 viewrisktiming6 viewretime0 viewretime6"
    COMPACT_LABEL=trial EFFORT=max python "$D/evaluate.py" $groups
    python "$D/compare_models.py" trial

The command example uses Bash. Set MODEL, RESPONSES_URL and API_KEY for the intended provider. Use a unique identifier for each trial. The evaluator refuses to overwrite compact predictions. For another API, save each compact/GROUP/LABEL.json with the model, raw answer string and usage (OpenAI Responses or Chat Completions fields). The comparison takes one or more labels and renders comparison.html locally. It scores only completed groups, with strict JSON matching. Check coverage before comparing results.

Each prompt uses one PNG. Motion boards retain the first stereo pair and all five independent commands. They share a crop covering the colored markers plus padding and keep the signed angles. Probe boards arrange all five targets in rows with marked left, clean left and clean right views. The prompt and images are separate from the reference answers. These boards omit adjacent stereo pairs and rescale the views, so use the compact baseline for comparisons.

The same GPT-6.3 Astra low endpoint reported 157,920 input tokens for the original 50 decisions and 31,520 for the compact version. This measures input usage only. Max reasoning can dominate the total token count. Reported usage excludes unsuccessful requests.

### Compact pilot scores

| Requested route and effort | Single /10 | Ordered /10 | Probe /10 | Timing /20 | Total /50 | Accuracy | Input tokens | Output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Team Plan DeepSeek V4.1 Flash 1214 Max | 3 | 2 | 0 | 2 | 7 | 14% | 12,751 | 393,536 |
| Ark GLM 5.4 Max | 4 | 2 | 1 | 3 | 10 | 20% | 41,071 | 478,518 |
| Ark Kimi K3.1 Pro Max | 7 | 3 | 1 | 4 | 15 | 30% | 45,972 | 225,905 |
| Ark GPT-6.2 Astra Max | 6 | 1 | 3 | 6 | 16 | 32% | 10,246 | 102,895 |
| GPT-6.3 Astra Low | 5 | 2 | 5 | 5 | 17 | 34% | 31,520 | 7,702 |
| **GPT-6.3 Astra xhigh** | **5** | **8** | **5** | **9** | **27** | **54%** | **31,520** | **290,543** |

All 50 decisions per row have a completed response. Counts cover scored requests only. Truncated or timed-out requests were excluded and retried. Some requests used explicit brevity instructions and different output caps. Kimi used Chat Completions. Kimi single groups and the first GLM ordered group used two requests per sheet (2 + 3 questions). Other groups used five questions per sheet. Efforts are requested settings. Provider token accounting differs.

These scores are exploratory. All tasks reuse the same two recordings and selected stress cases. Small printed numbers and crop resampling may contribute to errors. A uniform guess scores 20% on single and 5% on the other task types. A low score does not establish human solvability.

### Astra Low vs xhigh

The xhigh run scored **27/50 (54%)**, up 20 percentage points from Low. Ordered interventions accounted for six of the ten additional correct decisions. Timing was the only task below 50% for xhigh.

| Decisions | Low | xhigh | Wrong → right | Right → wrong | Both right | Both wrong |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Single | 5/10 | 5/10 | 3 | 3 | 2 | 2 |
| Ordered | 2/10 | 8/10 | 7 | 1 | 1 | 1 |
| Probe | 5/10 | 5/10 | 1 | 1 | 4 | 4 |
| Timing | 5/20 | 9/20 | 6 | 2 | 3 | 9 |
| **All** | **17/50** | **27/50** | **17** | **7** | **10** | **16** |

Both runs used the same ten contact sheets, five decisions per request, identical prompts, high image detail and no tools. All ten xhigh requests completed on the first attempt. Input usage was identical. The xhigh run used 37.7 times as many output tokens. Timing includes 5/10 on the first sample and 4/10 on the retime sample.

To repeat the comparison with the compact inputs and Bash variable above, set MODEL to the GPT-6.3 Astra route and use fresh result labels.

    COMPACT_LABEL=low EFFORT=low python "$D/evaluate.py" $groups
    COMPACT_LABEL=xhigh EFFORT=xhigh python "$D/evaluate.py" $groups
    python "$D/compare_models.py" low xhigh
