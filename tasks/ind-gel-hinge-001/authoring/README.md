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

The colour slopes and motion of markers jointly encode the contact. The solver uses a regularized map from local colour averages to six load components, then fits **one** line to the entire set of threshold crossings. The coefficient of ΔF is p × u, perpendicular to the coefficient u of ΔM. The norm of u is fixed, the sign of u is unobservable, and translation along the axis cannot affect the moment. Scoring the closest point and accepting either sign remove both ambiguities. The logistic transition accounts for imperfect visual load estimates. The reference reproduces 700/800 crossing states. These are diagnostic predictions, not separate scored items.

The six normalized differential-wrench columns have singular values 52.25, 32.95, 25.10, 16.69, 7.61 and 4.37. All 20 starts agree within 0.01 in loss. The local information matrix in four line coordinates is full rank. Conditional local standard deviations are 1.33° and 2.40° in direction, and 0.37 and 0.85 mm in position. This quantifies local sensitivity under the assumed smooth model. Finite bits cannot specify an exact real-valued line, and this test does not prove global uniqueness outside the tolerance region. The 8° and 2.5 mm limits are approximately three times the larger component scales. At an 18 mm lever, an 8° change also corresponds to about 2.5 mm of transverse motion.

| Control or fit | Angle error (°) | Origin-foot error (mm) | Reward |
| --- | ---: | ---: | ---: |
| Full fit | 3.840 | 1.470 | 1 |
| Omit test sheet 0 | 1.962 | 0.627 | 1 |
| Omit test sheet 1 | 6.439 | 1.712 | 1 |
| Omit test sheet 2 | 2.410 | 1.540 | 1 |
| Omit test sheet 3 | 4.064 | 2.140 | 1 |
| Nearest image then mechanical fit | 8.952 | 2.421 | 0 |
| Five nearest images then mechanical fit | 5.865 | 2.683 | 0 |
| Twenty nearest images then mechanical fit | 3.196 | 1.688 | 1 |
| Signed linear readout | 55.270 | 9.895 | 0 |
| Permuted image estimates | 46.338 | 32.592 | 0 |
| Calibration CSV paired in file order | 51.058 | 16.001 | 0 |

The 20-neighbour success shows that the mechanics stage can tolerate an elementary visual estimator. All three nearest-neighbour controls receive the same nonlinear unsigned-axis solver. Generic signed regression misses the axis. The physical decoder and the controlled nature of the switch warrant review. For a uniformly random undirected line, the angular check alone passes with probability 1 − cos(8°) ≈ 0.97%.

A trained human would have to compare weak spatial deformation across different loads and retain a consistent undirected axis across hundreds of paired measurements. This is an observation about the task, not a measured human score. See [evaluation](EVALUATION.md) for the model results.
