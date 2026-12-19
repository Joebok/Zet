# Head-Image Edit operations

Operation wording for the independent pipeline. Character-specific visibility and anatomy belong in HEAD_EDIT_* character sections.

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_FRONT -->
Create one upright, eye-level frontal head portrait, facing the viewer. Center the facial midline with equal underlying cheek exposure, while preserving asymmetric hair and its natural occlusion.
<!-- ZET:END HEAD_EDIT_OPERATION_FRONT -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_FRONT_LEFT_3_4 -->
Edit Image 1 to show the same head from its anatomical left side in front three-quarter view, approximately 45 degrees from front. The nose points screen-left, offset from the facial midline; the far cheek is visibly foreshortened. The anatomical-left side of the head is nearest the camera on screen-right.
<!-- ZET:END HEAD_EDIT_OPERATION_FRONT_LEFT_3_4 -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_FRONT_RIGHT_3_4 -->
Edit Image 1 to show the same head from its anatomical right side in front three-quarter view, approximately 45 degrees from front. The nose points screen-right, offset from the facial midline; the far cheek is visibly foreshortened. The anatomical-right side of the head is nearest the camera on screen-left.
<!-- ZET:END HEAD_EDIT_OPERATION_FRONT_RIGHT_3_4 -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_LEFT_PROFILE -->
Edit Image 1 by rotating the whole head 90 degrees toward screen-left into a true anatomical-left profile. The nose points screen-left. The far side is occluded by the head and hair, including the far eye, brow and cheek.
<!-- ZET:END HEAD_EDIT_OPERATION_LEFT_PROFILE -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_RIGHT_PROFILE -->
Edit Image 1 by rotating the whole head 90 degrees toward screen-right into a true anatomical-right profile. The nose points screen-right. The far side is occluded by the head and hair, including the far eye, brow and cheek.
<!-- ZET:END HEAD_EDIT_OPERATION_RIGHT_PROFILE -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_BACK_LEFT_3_4 -->
Edit Image 1 to show the same head from behind and on its anatomical left side, a rear-left three-quarter view approximately 135 degrees from front. The back of the head is the dominant surface; the near anatomical-left side of the head is on screen-left. Show mostly the back of the skull with only a limited near-side facial contour. Reproject the entire head, hairstyle and attached features together, preserving authored visibility and natural hair occlusion. The face may be fully hidden.
<!-- ZET:PROMPT_PACKET {"version":1,"references":[{"id":"selected-front","role":"character_identity","label":"Selected FRONT from this Head-Image Edit batch","audience":"analysis","source":{"kind":"batch_view","view":"FRONT","state":"selected"}}]} -->
<!-- ZET:END HEAD_EDIT_OPERATION_BACK_LEFT_3_4 -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_BACK_RIGHT_3_4 -->
Edit Image 1 to show the same head from behind and on its anatomical right side, a rear-right three-quarter view approximately 135 degrees from front. The back of the head is the dominant surface; the near anatomical-right side of the head is on screen-right. Show mostly the back of the skull with only a limited near-side facial contour. Reproject the entire head, hairstyle and attached features together, preserving authored visibility and natural hair occlusion. The face may be fully hidden.
<!-- ZET:PROMPT_PACKET {"version":1,"references":[{"id":"selected-front","role":"character_identity","label":"Selected FRONT from this Head-Image Edit batch","audience":"analysis","source":{"kind":"batch_view","view":"FRONT","state":"selected"}}]} -->
<!-- ZET:END HEAD_EDIT_OPERATION_BACK_RIGHT_3_4 -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_BACK -->
Edit Image 1 to show the same head directly from behind, rotated 180 degrees from front. Keep the back of the skull and nape square to the camera, with the face pointing straight away and no facial features visible.
<!-- ZET:PROMPT_PACKET {"version":1,"references":[{"id":"selected-front","role":"character_identity","label":"Selected FRONT from this Head-Image Edit batch","audience":"analysis","source":{"kind":"batch_view","view":"FRONT","state":"selected"}}]} -->
<!-- ZET:END HEAD_EDIT_OPERATION_BACK -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_FRONT_SOURCE -->
Edit Image 1 into an upright eye-level FRONT head reference of the same phase. Center the facial midline with equal underlying cheek exposure while preserving asymmetric hair. Preserve the character's established appearance.
<!-- ZET:END HEAD_EDIT_OPERATION_FRONT_SOURCE -->

<!-- ZET:BEGIN HEAD_EDIT_OPERATION_FRONT_PHASE_CHANGE -->
Edit Image 1 into an upright eye-level FRONT head reference of the target phase. Center the facial midline with equal underlying cheek exposure while preserving asymmetric hair. Apply the authored phase changes while retaining the same person's identity.
<!-- ZET:END HEAD_EDIT_OPERATION_FRONT_PHASE_CHANGE -->
