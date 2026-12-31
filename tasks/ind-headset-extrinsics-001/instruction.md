# Recover a lost head-mounted camera calibration

A rigidly mounted fisheye camera and a tracking system recorded four short bouts of manipulation. The export retained the body motion at 30 Hz but only every twentieth camera exposure. All photographs were pooled, losing their timestamps and bout identifiers. Both the optical and mechanical calibrations were lost. Recover the lens projection, the correspondence between photographs and body poses, the **one** camera-to-body transform and the **one** sampling phase shared by all four bouts. The hands and manipulated objects can move independently of the room.

## Records

- `/workspace/motion.json` contains `poses` indexed by bout ("0" through "3"). Each list has 150 rows in time order, indexed from 0. Each row is the top three rows of a homogeneous transform mapping a column vector from body coordinates at that instant to that bout's fixed reference frame. The last column is in metres. Different bouts have independent reference frames.
- `/workspace/view00.jpg` through `/workspace/view31.jpg` contain the 32 exposures, shuffled across bouts. In each bout the original chronological exposure index j runs from 0 through 7. Its pose row is **20 j + phase**, where phase is a single unknown integer from 0 through 9 inclusive. There are no other missing ticks or time offsets.
- Pixel coordinates start at (0,0) at the centre of the upper left pixel. The camera axes are right, down, forward. All frames share the same intrinsics and rigid mount. No physical dimensions of the room or objects are assumed.

## Lens

The camera has a smooth central fisheye projection, almost equidistant near the centre, with slight decentring distortion. A useful starting point for the scale is about half the image height in pixels per radian. The optical axis is near the image centre. Every image has the same unknown projection.

For a unit ray at angle t from the forward axis, the radial component of the projection has length r(t) in pixels. In radians, the manufacturer uses a smooth odd polynomial in t through degree 13. For azimuth a, put v = r(t) (cos(a), sin(a)). The pixel in the original image is

    (cx, cy) + v + dot(v,v) b + 2 dot(v,b) v

where b is a small fixed two-vector. The principal point (cx, cy) is the projection of the forward axis. Report r **before** the decentring terms, or equivalently the half-distance between projections at opposite azimuths. Only values inside the observed aperture are requested.

## Deliverable

Write a single JSON object to `/workspace/answer.json`. Replace the placeholders with numbers.

    {"lens_px": [<cx>, <cy>, <r20>, <r40>, <r60>, <r70>], "order": [<id>, ...], "phase": <integer>, "center_mm": [<x>, <y>, <z>], "quaternion_wxyz": [<w>, <x>, <y>, <z>]}

In `lens_px`, give the principal point followed by the radial lengths at incidence angles 20°, 40°, 60° and 70° in that order. Use pixels for all six values.

The 32 integers in `order` must list the photograph IDs (0 to 31, each once) in chronological order within bout 0, followed by bouts 1, 2 and 3 in that order. For example, the ID of `view09.jpg` is 9.

The centre is the camera origin expressed in the body frame in **millimetres**. The nonzero quaternion is scalar first and rotates camera vectors into the body frame using the right-hand rule. It will be normalized and either sign is accepted.

All five checks must pass for reward 1. The absolute error of each of the six lens entries must be at most **3 pixels**. The complete order and phase must match exactly. The Euclidean centre error must be at most **5 mm** and the shortest 3-D rotation angle between the submitted and calibrated orientations must be at most **0.35 degrees**. The phase must be a JSON integer. Use finite JSON numbers in the vectors, exactly the lengths and keys shown, and no duplicate keys. Invalid or absent answers score 0.
