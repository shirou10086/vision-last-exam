# Reading a spacecraft control loop from its science images

The unknown is an off-field light signal coupled through the attitude controller to a spatial pattern of optical motion. The science stars are physically distinct. A transit measurement such as [#208](https://github.com/vision-last-exam/vision-last-exam/pull/208) looks for a change of flux at the source. The guide target here is absent from every image. The first part of the inference reconstructs which optical fields moved together, in which directions and at which radii. The second uses the calibrated pattern to measure the hidden modulation and its rotational imprint.

## Provenance and reproduction

Data come from Kepler Q2. See the [Kepler Data Characteristics Handbook](https://archive.stsci.edu/kepler/manuals/Data_Characteristics.pdf) §4.5 for guide-star effects and the [FGS data release](https://archive.stsci.edu/missions/kepler/doc/KSCI-19112.pdf) for the telemetry format. The auxiliary star list associates module 05, index 06 with KIC 007232520 in Q2. The guide loop is the physical interpretation. The scored frequency, phase and roll are measured quantities. The data do not establish exclusive causality for every individual fluctuation.

The sample geometry was set using the NASA Exoplanet Archive `keplerstellar` catalog, delivery `q1_q17_dr25_stellar`, magnitude range 11.8 to 12.9. In the local coordinates ((RA − 290.6667) × 0.713, Dec − 44.5) degrees, take the nearest targets to 12 points spaced by 30° on a 5.3° ring. Offset a second ring by 15°. Selection uses catalog coordinates and brightness only. The released approximate geometry uses 0.71 for the RA scale on both rings. Withheld fields that share a public readout channel are excluded, leaving eleven channels.

1. Use `TARGETS` from [images.py](images.py) and `HOLDOUT` from [ground.py](ground.py). For each nine-digit zero-padded KIC number K, download `https://archive.stsci.edu/missions/kepler/target_pixel_files/FFFF/K/kplrK-2009259160929_lpd-targ.fits.gz` where FFFF is the first four digits of K. Store as `K.fits.gz` under `science/` or `withheld/`, respectively.
2. Obtain the [FGS Q2 archive](https://archive.stsci.edu/missions/kepler/fgs/flc/kplr-flc-q02-xx.txt.tar.gz) as `guide.tar.gz`. The authoring environment used Astropy 8.0.3, NumPy 2.6.0, SciPy 1.18.1 and Pillow 13.0.0.
3. From this task directory run the following commands. The second needs only the pinned task environment and exposed assets.

```sh
python authoring/ground.py guide.tar.gz withheld science
python authoring/controls.py environment/assets
```

The generator reads real calibrated flux after the first 12 long cadences of Q2, screens quality flags and excludes windows around known pointing interruptions. It packs 16-bit samples after linear quantization. The PNG codec is lossless. The files expose neither FITS source IDs nor measured motion columns. A fixed permutation breaks file order. The physical orientation and position from each original FITS header identify its corresponding calibration record. The reference rotation, photometry and index mapping have separate provenance.

## Evidence for solvability

Short-timescale jitter is shared across the field after rotation into sky coordinates. Slow differential velocity aberration approximately scales with displacement from the optical axis. The solver scores a calibrated 90-day drift of order 0.25 pixels at unit radius and pairwise disagreement of the normalized high-pass trajectories. It solves the joint assignment by branch and bound. The linear assignment bound includes the drift costs and all interactions with already assigned fields. Every omitted pair cost is nonnegative. This certifies the first and second costs for this objective, 2.74026 and 2.86365. The unique minimizer recovers all twelve FITS associations. Changing the high-pass width and expansion to (5 ticks, 0.2 pixels) or (20 ticks, 0.3 pixels) preserves the solution.

Fit the spatial translation, expansion and roll at each tick. The joint east/roll spectrum has a peak of 0.16740 against 0.02813 for the strongest competitor outside a Rayleigh bin. The phase sign follows the westward response specified in the prompt. The solver recovers 2.83849 days and offsets [1.32085, −0.04607, 0.81711] days. Projecting the rotation on those crests gives −61.94 millionths of a pixel at five degrees.

The reference uses separately recorded guide photometry corrected by the median of the same module, in half-hour bins overlapping the public sampling window. Its period is 2.824061 days, with offsets [1.37397, −0.06259, 0.70940] days. The roll reference of −54.51 millionths of a pixel is from the withheld channels' POS_CORR motion polynomials, projected at the guide phases. Both streams belong to the same spacecraft. Only the observing window is shared with the science pixels in the guide fit.

The 0.10-day allowance spans roughly one Fourier resolution element near this period over the usable baseline. A 0.35-day phase allowance corresponds to about one eighth of a cycle. A 20-millionth-pixel roll allowance covers the observed 7.43 error and sensitivity to changing the drift filter to 40 or 60 ticks (−53.61 and −66.95). Using even and odd north-sorted records separately gives −64.70 and −69.50 after registration. An earlier split by even and odd **KIC rank** yielded −67.19 and −76.04. The latter misses by 1.53 beyond tolerance. All 12 fields are included in the task.

## Controls and limitations

A drift-only intensity-centroid assignment scores 7/12 records. It recovers all five numerical conditions when followed by the same physical decoder. Keeping the arbitrary file index instead gives one correct numerical condition, including a roll of +92.36. This is why the task explicitly requests the focal-plane association. A correct scalar period alone leaves the geometry uncertain. The [agent evaluation](EVALUATION.md) includes earlier versions.

The roll amplitude is about one part in 18,000 of a pixel. Magnifying individual exposures does not expose its sign directly. Inferring it requires integrating thousands of samples and separating the expansion and translation modes. This scale motivates the visual difficulty. A trained-observer trial has not been conducted.

## Roll reference uncertainty

From the task directory, `python authoring/uncertainty.py science withheld` checks that the 11 reference readout channels are mutually distinct and separate from the public ones. Removing each reference channel in turn and repeating the field decomposition gives signed responses from −61.27 to −44.24 millionths of a pixel. The channel jackknife standard error is 13.79 millionths of a pixel. This measures sensitivity to the choice of sensors. All eleven observe the same spacecraft, so this statistic cannot assess common calibration bias.

## Can sampling gaps reveal the period?

The guide analysis uses the public observing window, so a periodic pattern of missing data is a possible shortcut. Run `python authoring/missing.py environment/assets` to discard all photometry and retain only which stamps are entirely black. The strongest floating-mean spectral peak of the number of available detectors occurs at 5.0684 days. Using only the indicator that five or more detectors are available gives 4.7529 days. Both miss the guide period by more than 1.9 days. This ablation reads the pixel mask and is separate from the no-media agent control.
