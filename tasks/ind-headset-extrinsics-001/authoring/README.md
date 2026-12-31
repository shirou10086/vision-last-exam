# Recovering a rigid mount with no image timestamps

The input is one calibration problem. All 32 images share the same camera mount and sample phase. The unknown assignment crosses recording boundaries. A temporal head–wrist match such as [#587](https://github.com/vision-last-exam/vision-last-exam/pull/587) has two image streams. Here the second stream contains only tracker poses. The static room supplies constraints even while a hand moves a prop. Neither a hand trajectory nor the prop path used in [#222](https://github.com/vision-last-exam/vision-last-exam/pull/222) enters the answer.

[The sampling code for #222](https://github.com/vision-last-exam/vision-last-exam/pull/222/files) draws Aria clips 1850, 1852, 1855, 2232, 2533, 2534, 2535 and 2685. Here the four Quest 3 recordings come from a different device split. No original clips overlap. The measurements also differ from the reciprocal object bearings in [#532](https://github.com/vision-last-exam/vision-last-exam/pull/532) and the minimum-motion pivot of two tracked marker frames in [#686](https://github.com/vision-last-exam/vision-last-exam/pull/686). The unknown here includes a nonlinear lens projection shared across bouts.

## Rebuild and provenance

Download `clip-000000.tar`, `clip-000001.tar`, `clip-000002.tar` and `clip-000006.tar` from [HOT3D train_quest3](https://huggingface.co/datasets/bop-benchmark/hot3d/tree/main/train_quest3) to a single directory. These were the four clips available for this experiment before calibration was attempted. Run from the task directory with Python 3.12 and the packages in the Dockerfile.

```sh
python authoring/build.py /path/to/train_quest3
python authoring/ablate.py environment/assets
```

The source camera is 1201-1. The build keeps the original JPEG bytes, checks for EXIF and comments and uses anonymous names. The sampling and permutation seeds are fixed independently. The ground truth is the recorded rigid calibration and the indexing of actual exposures in the source tarballs. CC BY-SA 4.0 applies to these sequence images and the derived camera records. See [NOTICE](../NOTICE). No hand annotations or 3-D models are redistributed.

The export stores a camera pose C and the factory transform X from camera to device. The body record is reconstructed as B = C X⁻¹ and expressed relative to the start of each bout. It is **not an independent IMU recording**. No C is exposed. For every hypothetical rigid X′, the latent camera sequence B X′ gives exactly the same body record when normalized with X′. Body poses alone therefore cannot select X. The images constrain which latent camera trajectory is consistent with the room. Rounding the relative poses to seven decimal places also removes source-specific floating point tails. The optical reference comes from the source FISHEYE624 calibration. The image centre and the four angular radii are computed before decentring distortion. The four radii, expressed in pixels, follow directly from the source focal scale and its six radial coefficients. No camera intrinsics are in the solver assets.

## Solvability and ambiguity checks

1. Bootstrap with a centred equidistant approximation at half the image height per radian. Estimate relative rotations on the central portions of all 496 image pairs, using robust estimates to reject moving objects. Rotation angle is invariant under conjugation by the unknown mount. This converts the assignment into four coupled embeddings of eight tracker instants in the 32-view graph.
2. For each phase, score each available edge by the logarithm of one plus the squared angle error in units of 0.005 rad, capped at 5. A missing edge costs 4. A bounded search finds an incumbent. An exhaustive second pass prunes partial embeddings with a lower bound that charges every remaining vertex its cheapest set of edges to assigned vertices. It ignores injectivity for those vertices and omits their mutual edges, so it never overestimates the optimum. At the winning phase each bout has exactly one placement cheaper than its incumbent plus one. The placements are disjoint. At all other phases no bout can achieve even one quarter of the winning total plus one. This certifies uniqueness **for the measured angle graph and stated objective**. The Harbor incumbent costs 75.201 at phase 7, versus 188.528 and 197.301 for the next two bounded-search results. Feature selection can change these costs across platforms. Both development and Harbor builds passed the exhaustive check.
3. Align the rotation vectors and fit the mount and inverse lens model jointly to the epipolar residuals. For a relative body motion (A,b), the predicted relative camera motion is (Qᵀ A Q, Qᵀ(b + A c − c)). Rotations about multiple axes constrain Q and the metric tracker translations resolve the scale of c. The estimator fits a smooth inverse radial polynomial with a first-order decentring correction. It numerically inverts this curve to report radii. This avoids grading poorly conditioned high-order coefficients.
4. Across 112 image pairs the Harbor solution uses 38,222 correspondences. It recovers all 32 slots with a centre error of 1.335 mm, an orientation error of 0.2002° and a worst lens-entry error of 1.492 pixels. The tolerances use a common angular scale. At the central scale 0.35° is about 3 pixels. At a working distance of 0.8 m the same angle spans 4.89 mm. Joint calibration matters especially on the periphery.

## Comparison on identical inputs

The two-stage control in `ablate.py` receives the inferred order, keeps the initial equidistant lens, estimates essential matrices with SIFT and MAGSAC, then solves a linear translation-direction system. Its 70° radius is off by 18.09 pixels. Omission runs retain the inferred correspondence and re-estimate the optics, extrinsic and phase using three bouts. This tests continuous parameter stability separately from discrete assignment.

| Estimator | Centre error (mm) | Rotation error (°) | Worst lens entry (pixels) | Phase |
| --- | ---: | ---: | ---: | ---: |
| Two-stage | 51.799 | 0.538 | 18.090 | 7 |
| Omit bout 0 | 1.860 | 0.169 | 0.908 | 7 |
| Omit bout 1 | 1.778 | 0.210 | 1.517 | 7 |
| Omit bout 2 | 1.977 | 0.214 | 1.202 | 7 |
| Omit bout 3 | 4.422 | 0.343 | 3.906 | 7 |

Omitting bout 3 fails the principal-point x tolerance. The full set supplies stronger evidence than every individual subset. The discrete assignment certificate does not establish global uniqueness of every continuous lens coefficient.

The ordering alone has 32! possible assignments. Even with unlimited zoom, a human must relate the subpixel residuals across changing viewpoints to a single off-axis camera centre and the unknown wide-angle lens. This observation motivates the task. There has been no trained-observer study. See [evaluation](EVALUATION.md) for agent trials and controls.

## File-size shortcut

Run `python authoring/metadata.py environment/assets` without reading the image bytes. Motion blur might make fast exposures more compressible. Ranking JPEG byte counts against adjacent tracker angular or linear speed gets at most 3 of 32 positions across all ten phases for each speed measure. At the correct phase, angular speed gets 1 position and linear speed gets 0.

## Continuous parameter sensitivity

Run `python authoring/conditioning.py environment/assets` for a second check that uses the released pixels and body poses only. After recovering the assignment, the script differentiates the signed angular epipolar error at the image-only solution. It holds robust weights fixed and normalizes the Jacobian columns. The resulting 15 columns have full local rank. The largest and smallest singular values in the development run were 2.553 and 0.00374. Weakly constrained combinations of polynomial coefficients are one reason to score angular radii directly.

For independent zero-mean epipolar noise with standard deviation 1/512 radians (about one pixel), propagation through that linearization gives maximum component standard deviations of 0.027° in orientation, 0.249 mm in position and 0.250 pixels across the six reported optical values. This calculation conditions on the fit and the chosen correspondences. Multiple pairs reuse the same exposures and tracker poses. Correlations, lens-model bias and a wrong match can cause much larger errors, as the omission experiments illustrate.
