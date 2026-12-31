# A line of action from deformable contact

The contact images and synchronized six-component wrenches are real. The switch is a controlled, virtual mechanics experiment on recorded loads. The hidden line is the known geometry of that experiment. No claim is made that an actual hinge was located by the data collectors. Reconstructing a spatial line from unsigned changes of moment differs from ranking normal forces in [#676](https://github.com/vision-last-exam/vision-last-exam/pull/676) and identifying a motion capture log in [#682](https://github.com/vision-last-exam/vision-last-exam/pull/682).

## Data and ground truth

Use the [TaF-Dataset](https://huggingface.co/datasets/jiamig/taf-dataset/tree/239c8ee8156bf11eb6d6c11c004f9a8721528d9d) sequence `taf_dataset/custom_designed/custom_designed_6*6_mark_obj1`. The files are `videos/observation.image/chunk-000/file-000.mp4` and `data/chunk-000/file-000.parquet`. Use these original files together. In inspection of a third-party MCAP conversion, several different load records had identical decoded optical frames. They were excluded from the entire build.

Run the following from the task directory. Reproduction used Python 3.12, PyAV 19.1.0 and PyArrow 27.0.0 in addition to the task dependencies. Only the authoring stage needs those two additional packages.

```sh
python authoring/build.py /path/to/file-000.mp4 /path/to/file-000.parquet
python authoring/controls.py environment/assets
```

There are 25,453 original timestamps at 30 Hz. The exporter verifies the global indices and video times. It takes 1,600 distinct optical observations from even recording blocks for calibration and 1,600 from odd blocks for testing. All nine blocks contribute. The fixed seed determines an isotropic axis, a point projected onto its normal plane, and uniform samples without replacement. Frame selection uses no force labels, agent answers or prediction residuals. The source images are reduced to 64 × 64 using area averaging and packed in eight lossless sheets. The split prevents matching a test frame to its immediate temporal neighbours in the same recording block.

For each pair the generator takes the recorded force difference ΔF and torque difference ΔM from the independent load cell. It evaluates |u · (ΔM − p × ΔF)| > 15 N mm before quantization. The 15 N mm scale corresponds to a 1 N transverse force at 15 mm. There are 353 positive switches. The nearest margin is 0.00593 N mm. No inferred wrench enters this calculation. Neither calibration records nor the 800 bits give individual test forces.

## Inverse mechanics and identifiability

The calibration packet is an imposed recording constraint. Each packet keeps an unordered set of 16 complete force/torque records. It preserves real simultaneous measurements, and the row permutation is independent of the image ordering. The generator fixes one permutation per packet with a separate seed. The same eight sheets, measurements, switch bits, hinge and tolerances were used in the earlier paired experiment. Only the grouping information changed.

Within each packet the mean visual descriptor and the mean wrench correspond exactly. The solver learns an initial linear map between these paired means. It then assigns the sixteen load vectors to the sixteen images by minimum total squared error in standardized wrench space. Three rounds of assignment and refitting use leave-one-out predictions to prevent one image from confirming its own provisional match. They recover 1,381, 1,460 and 1,465 of the 1,600 hidden matches. Only the audit compares these estimates with the generator. Ambiguous individual matches are nuisance variables. The answer concerns the hinge alone.

The colour slopes and motion of markers jointly encode the contact. After imputation, the solver fits **one** line to the entire set of threshold crossings. The coefficient of ΔF is p × u, perpendicular to the coefficient u of ΔM. The norm of u is fixed, the sign of u is unobservable, and translation along the axis cannot affect the moment. Scoring the closest point and accepting either sign remove both ambiguities. The logistic transition accounts for imperfect visual load estimates. The reference reproduces 697/800 crossing states. These are diagnostic predictions.

The six normalized differential-wrench columns have singular values 52.22, 33.11, 25.16, 16.50, 7.50 and 4.15. Nineteen of 20 starts agree within 0.01 of minimum loss. The local information matrix in four line coordinates is full rank. Conditional local standard deviations are 1.35° and 2.44° in direction, and 0.37 and 0.86 mm in position. This quantifies local sensitivity under the assumed smooth model. Finite bits cannot specify an exact real-valued line, and this check cannot prove global uniqueness outside the tolerance region. The 8° and 2.5 mm limits are approximately three times the larger component scales. At an 18 mm lever, an 8° change also corresponds to about 2.5 mm of transverse motion.

| Control or fit | Angle error (°) | Origin-foot error (mm) | Reward |
| --- | ---: | ---: | ---: |
| Packet means alone | 5.820 | 3.603 | 0 |
| One assignment | 4.531 | 1.735 | 1 |
| Two assignments | 3.659 | 1.418 | 1 |
| Full fit, three assignments | 3.706 | 1.352 | 1 |
| Omit test sheet 0 | 1.936 | 0.511 | 1 |
| Omit test sheet 1 | 6.197 | 1.606 | 1 |
| Omit test sheet 2 | 2.347 | 1.429 | 1 |
| Omit test sheet 3 | 3.160 | 2.080 | 1 |
| Nearest image, assume file order | 60.584 | 19.521 | 0 |
| Five nearest images, assume file order | 27.599 | 15.211 | 0 |
| Twenty nearest images, assume file order | 81.086 | 62.299 | 0 |
| Signed linear readout | 55.474 | 9.913 | 0 |
| Permuted image estimates | 46.468 | 32.494 | 0 |
| Calibration CSV alone in file order | 64.093 | 17.987 | 0 |

The earlier paired export allowed 20-neighbour visual estimates followed by physical inversion to pass (3.196°, 1.688 mm). In the current task, treating the CSV row as the image index loses the correspondence. The packet-mean control uses the correct grouping and the same nonlinear unsigned-axis solver. It misses the position threshold. One assignment already recovers enough correspondence for both estimates to be accurate. For a uniformly random undirected line, the angular check alone passes with probability 1 − cos(8°) ≈ 0.97%.

A trained human would have to compare weak spatial deformation across different loads and retain a consistent undirected axis across hundreds of paired measurements. This is an observation about the task, not a measured human score. See [evaluation](EVALUATION.md) for the model results.

## Independent check of the switch geometry

Run `python authoring/identifiability.py /path/to/file-000.parquet` to audit the mechanics with the **withheld** load-cell measurements. This code is separate from the image solver. It measures ambiguity due to losing sign and amplitude in the switch. It cannot bound the full error of estimating loads from pixels.

Write the unknown six-vector as w = (m, u) with m = p × u. Each inactive test gives a slab |D w| ≤ 15, with D the row of differential wrench components. For one active test choose the positive sign, which fixes the otherwise arbitrary line orientation. Bound every remaining active scalar product by linear programming over the current polytope. If one sign is impossible, add the other sign as a constraint. Even without the unit-length and orthogonality conditions, this forced 258 signs in the first round and the other 94 in the second.

Taking coordinate bounds over the resulting outer polytope gives a numerical enclosure. For unit u the closest point is u × m. Its distance to the reference is at most the norm of the moment-vector error plus the direction-vector error times the reference moment-vector norm. With the recorded wrenches this bounds the direction error by 2.30° and the closest-point error by 1.34 mm, both rounded up. The calculation uses floating-point linear programming with a 0.0001 sign margin. This bound concerns the switch physics alone. The image-only estimator and its sheet omissions are the public-input evidence.

## Can the flags alone reveal the hinge?

`python authoring/switch_only.py /path/to/file-000.parquet` gives a hypothetical observer **more** data than the metadata control, namely every withheld wrench pair without its index. The 800 switch bits admit a line parallel to y through (0, 0, −0.623) mm and a line parallel to z through (−16.113, 0, 0) mm with different pair permutations. The script finds these points by sweeping the threshold crossings on a perpendicular line, then reproduces all 800 flags with each solution before rounding the reported coordinates. Their directions differ by 90°. The correspondence between deformation and load matters even if the exact population of differential wrenches is known.

The closest TaF comparison [#676](https://github.com/vision-last-exam/vision-last-exam/pull/676) uses `gs_mini/gs_mini_obj1`. The recordings here are from the custom marked sensor. [#682](https://github.com/vision-last-exam/vision-last-exam/pull/682) uses YCB-Slide.
