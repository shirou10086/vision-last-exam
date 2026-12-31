# Locate the hinge sensed through a deformable pad

An optical tactile sensor photographs a soft gel under load. Its colour field and the motion of the embedded dark markers both depend on the applied wrench. The gel and a six-axis load cell were recorded together. Use these real measurements to calibrate one **virtual hinge**. This is a mechanics experiment on recorded loads. There is no visible hinge.

## Observations

Each PNG in `/workspace` is a 20 by 20 mosaic of 64 by 64 colour images. Read tiles left to right, then top to bottom, continuing in file number order. The two series are indexed separately from zero.

* `cal0.png` through `cal3.png` contain 1,600 calibration states. The calibration export preserved packet numbers but lost the correspondence inside each packet. Calibration tiles 16k through 16k+15 correspond one-to-one to rows 16k through 16k+15 of `wrenches.csv` (zero-based, excluding the header), in an independently randomized order for each k from 0 through 99. Each row is one simultaneous measurement of force F in newtons and moment M in newton millimetres about the load-cell origin. No packet boundaries are lost. Components use the same right-handed Cartesian frame throughout.
* `load0.png` through `load3.png` contain 1,600 other load states recorded with the same apparatus in separate acquisition blocks. The corresponding wrenches are withheld. Each pair of consecutive images (2j, 2j+1) is one differential test. The image series were sampled in random order before forming packets or pairs. The switch index is known exactly. There is no temporal order to exploit.
* `switch.json` contains 800 bits. Bit j equals 1 exactly when the **magnitude of the change** in signed moment about the hinge between the two states of test j exceeds **15 N mm**. Otherwise it equals 0. All tests share one stationary straight hinge axis. The bits were computed from the measured wrenches before rounding and are the only virtual measurements.

For a unit direction u along the hinge and a point p on it (in mm), the signed moment is the component of the moment about p along u. Treat the wrench as a force plus a couple. The origin, axes and units are the ones used in the CSV. The uncertainty in estimating loads from gel images means an estimated hinge need not predict every bit correctly.

## Answer

Write one JSON object to `/workspace/answer.json` with these two three-component vectors in (x,y,z) order.

    {"direction": [<ux>, <uy>, <uz>], "point_mm": [<px>, <py>, <pz>]}

Give a nonzero direction and the point on the axis **closest to the load-cell origin**. Direction will be normalized. Either sign is accepted. Reward is 1 if both the acute angle between the lines is at most **8 degrees** and the Euclidean error of the reported closest point is at most **2.5 mm**. The point is graded as written. All other answers score 0, including missing files, invalid JSON, duplicate or additional keys, wrong vector lengths, booleans, strings and nonfinite values.
