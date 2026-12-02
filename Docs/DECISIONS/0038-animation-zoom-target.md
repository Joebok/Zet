# 0038: Compatible animation zoom targets

Status: accepted

Story animation version 1 already stores camera keyframes whose coordinates are
frame centers. Reinterpreting those coordinates would change existing exports.
An optional `camera_mode: "target"` marks keyframes whose coordinates identify a
point on the pinned image. The player clamps each keyframe center to the fitted
image and interpolates its rendered translation and zoom together; absent mode
preserves the previous framing. Text opacity remains in the
existing keyframe format, so no stored animation migration is required.

The 2026-12-02 interpolation correction preserves target endpoint framing while
removing per-frame axis clamps that produced direction changes during a zoom.
Linear segments now follow straight paths; explicit easing still applies.
