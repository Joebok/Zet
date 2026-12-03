<!-- ZET:BEGIN IMAGE_PROMPT_ONLY -->
# Render Task

<!-- ZET:BEGIN LOCAL_PIPELINE_ONLY -->
{{DRESSING_EDIT_TASK}}
<!-- ZET:END LOCAL_PIPELINE_ONLY -->
<!-- ZET:BEGIN TRADITIONAL_PIPELINE_ONLY -->
Edit the supplied assembled character into one finished full-body costume reference of {{CHARACTER_NAME}}, {{CHARACTER_PHASE}}, wearing {{COSTUME_NAME}}.

Requested body view: {{BODY_VIEW_DISPLAY}}.
Requested head view: {{HEAD_VIEW_DISPLAY}}.

# Image Inputs

{{CHATGPT_IMAGE_INPUTS}}

# Change Contract

{{CHATGPT_CHANGE_CONTRACT}}

# Preserve Contract

{{CHATGPT_PRESERVE_CONTRACT}}
<!-- ZET:END TRADITIONAL_PIPELINE_ONLY -->

<!-- ZET:PROMPT_PACKET {"version":1,"references":[{"id":"selected-front","role":"character_identity","label":"Selected FRONT from this Dressing batch","audience":"analysis","views":["BACK_LEFT_3_4","BACK_RIGHT_3_4","BACK"],"source":{"kind":"batch_view","view":"FRONT","state":"selected"}}]} -->
<!-- ZET:END IMAGE_PROMPT_ONLY -->

<!-- ZET:BEGIN ANALYSIS_PROMPT_ONLY -->
# Review Specification

Judge the candidate image against the visible requirements below and the supplied reference images.

# Reference Images

{{CHATGPT_IMAGE_INPUTS}}
<!-- ZET:END ANALYSIS_PROMPT_ONLY -->

{{LOCAL_COSTUME_REFERENCE_GUIDANCE}}

{{LOCAL_CANONICAL_ART_STYLE}}

Replace only the generic fitment clothing, jewelry, equipment, and footwear controlled by the costume. Preserve the assembled character's identity, anatomy, body proportions, pose, body and head orientation, camera, and crop. Fit the costume to the existing body without altering the underlying anatomy or proportions. The garment's external silhouette is determined by its specified cut, construction, fit, and fabric drape rather than by the contours of the underlying body. Preserve the specified garment ease and the separation between fabric and body wherever the garment is loose-fitting.

Preserve the assembled character's dimensional facial planes, skin variation and hair detail at the output scale. Render the new costume in the same visual treatment, distinguishing woven cloth and seams, weighted folds, leather grain and creases, metal highlights and gemstone reflections. Do not simplify the face or exposed body while adding the costume. Supporting design images control their assigned visible details.

# Costume

{{COSTUME_DESCRIPTION_FACTS}}

{{COSTUME_VIEW_HEADING}}

{{COSTUME_DESCRIPTION_VIEW_OVERRIDES}}

{{EQUIPMENT_HEADING}}

{{EQUIPMENT_JEWELRY_PROPS_FACTS}}

{{EQUIPMENT_VIEW_HEADING}}

{{EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES}}

{{COSTUME_DESCRIPTION_VIEW_SUPPRESSION}}

# Pose, Contact, and Background

{{BODY_ORIENTATION_LOCK}}

{{HEAD_ORIENTATION_LOCK}}

{{FOOTWEAR_CONTACT}}

<!-- ZET:BEGIN IMAGE_PROMPT_ONLY -->
{{BACKGROUND_TREATMENT}}
<!-- ZET:END IMAGE_PROMPT_ONLY -->

# Constraints

Do not leave generic fitment clothing visible. Do not add unlisted garments, jewelry, equipment, weapons, or props. Do not change the character into a fashion or action pose, mirror the view, crop the body, or create a scene, collage, diagram, or multi-view sheet.
