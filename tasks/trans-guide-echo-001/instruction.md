# Read the guide star through a telescope's pointing error

Twelve science channels watched separate star fields. The association between the images and the focal-plane calibration records has been lost. An unseen guide star varied in brightness. A bias in the guide loop converted its light variation into minute shifts and roll of the whole field. Reconstruct the correspondence and recover the **dominant period and phase history of that guide star, and the roll it imprints on the science field**. None of the twelve science images contains the guide star itself.

## Data

`/workspace/field00.png` through `/workspace/field11.png` are lossless, single-channel **16-bit** mosaics of real exposures. Each contains 44 rows by 100 columns of 12 × 12 pixel stamps in chronological row-major order. Every detector uses the same clock. Stamp index i (starting at zero) is centred at t = i × 0.0204336 days. Use indices 0 through 4341. An all-zero stamp is missing. Do not close gaps in time.

A zero pixel means unsampled or padding. For every nonzero pixel with stored value D, the calibrated intensity in electrons per second is `offset + step * (D - 1)`. The `scales` table in `/workspace/geometry.json` gives these two coefficients per named file.

The separate `fields` array gives the twelve calibration records in order of increasing north coordinate. Every record belongs to exactly one image. The image numbers are randomized and independent of this order. For each record, `axes` maps a column vector of local pixel shifts (column right, row down) into common sky-plane shifts (east, north) at the same nominal plate scale. The detector's `position` is its approximate (east, north) offset from field centre in units of five degrees.

## Physical constraints

- Each cutout has fixed orientation on a rigid optical assembly. The fields share fast pointing jitter. Differential velocity aberration produces slow, approximately radial expansion, of order a few tenths of a pixel over this observation. Aperture losses and variable sources can distort individual motion estimates.
- The guide modulation is quasi-periodic. Greater guide flux drives a **westward** shift and a **clockwise** rotation in an east-right, north-up plot. The response has negligible time lag on the scale of one cycle.
- The guide signal is well below one pixel. Slow drift, gaps, changes of scale, attitude adjustments, intrinsic variation of individual stars and higher-amplitude disturbances at other frequencies are present. A local star's light curve need not track the guide flux.
- The withheld reference uses only the guide detector's photometry at times with at least five valid science stamps. Its period P is the strongest floating-mean sinusoidal fit in the frequency band **0.16 to 0.625 cycles per day** after correcting for photometric changes common to its sensor. Estimate P from the science pixels.
- Report the shift of the brightness crest in each of three consecutive 30-day windows starting on day zero. Within each window, fit a constant plus a single sinusoid of that same period P, allowing its amplitude and phase to change. For a window centred at c (15, 45 or 75 days), the requested offset is the time of the fitted maximum nearest c, minus c. Positive means later. Write offsets in chronological order.

## Roll response

Measure the signed tangential displacement at a field radius of five degrees, in **millionths of a pixel**. Positive means counterclockwise. This measures how much a pointing disturbance couples into roll, independently of translation or focus breathing.

For comparability, use the following definition. On each detector subtract the slow drift from the measured sky-plane positions with a Gaussian of standard deviation 50 ticks (normalized over available data, reflected boundaries, truncation at four standard deviations). Fit the residual displacement field at each tick with at least five detectors as the sum of common translation, uniform expansion and small rigid rotation about the field centre, with equal weight per available detector. Keep the rotation coefficient for unit field radius. At each time t let angle = 2π(t − c − offset)/P using the appropriate 30-day window. The requested roll is the coefficient of cos(angle) in a single least-squares fit of constant, cosine and sine to that rotation series across all usable ticks. The independent reference measures the same response with withheld detector motion records.

## Answer

Write exactly one JSON object to `/workspace/answer.json` with finite numbers replacing the placeholders.

    {"field_map": [<index>, ...], "period_days": <P>, "peak_offsets_days": [<first>, <second>, <third>], "roll_micro_px": <signed coefficient>}

The 12 entries of `field_map` give the zero-based index in `fields` for each image from `field00.png` through `field11.png`, in file number order. Use each JSON integer 0 through 11 once. The whole mapping must be correct.

The period must lie in [1.6, 6.25] days. Each offset must have magnitude at most half the submitted period. The period error must be at most **0.10 days**. Each offset must be within **0.35 days** of its reference, measured by the shortest circular distance modulo the reference period. The signed roll coefficient must be within **20 millionths of a pixel** of its reference. The registration and all five numerical conditions must pass for reward 1. Missing or malformed JSON, duplicate or additional keys, incorrect types, booleans, nonfinite values and wrong array lengths score 0.
