<!-- ZET:BEGIN IMAGE_PROMPT_ONLY -->
# Render Task

Create one finished full-character assembly for {{CHARACTER_NAME}}, {{CHARACTER_PHASE}} by joining the supplied head to the supplied body.

# Image Inputs

{{CHATGPT_IMAGE_INPUTS}}

# Change Contract

{{CHATGPT_CHANGE_CONTRACT}}

# Preserve Contract

{{CHATGPT_PRESERVE_CONTRACT}}
<!-- ZET:END IMAGE_PROMPT_ONLY -->

<!-- ZET:BEGIN ANALYSIS_PROMPT_ONLY -->
# Review Specification

Judge the candidate image against the visible requirements below and the supplied reference images.

# Reference Images

{{CHATGPT_IMAGE_INPUTS}}
<!-- ZET:END ANALYSIS_PROMPT_ONLY -->

<!-- ZET:BEGIN LOCAL_PIPELINE_ONLY -->
{{LOCAL_CHARACTER_ASSEMBLY_REFERENCE_GUIDANCE}}
<!-- ZET:END LOCAL_PIPELINE_ONLY -->

Put the head in Image 2 on the body in Image 1. Additional images guide only the specific details that cite them in Subject Details.
- Image 1 alone determines shoulder placement, torso orientation, pose, clothing and body geometry. Use Image 2 for the head and hairstyle; ignore incidental shoulders, torso and clothing in Image 2.
- Keep the supplied face, ears, apparent age, expression, and gaze unchanged. Preserve the hairstyle's color, texture, parting, volume and asymmetry.
- Apply any explicitly cited detail reference only to the detail named beside its image citation. Do not transfer its other appearance, background, pose, or framing.
- Keep the body's proportions, pose, stance, clothing design, framing, background, and orientation unchanged.
- Preserve the head's identity and natural scale relative to the body.
- Join the head and neck naturally, with local blending at the junction. Follow the lower-hair silhouette and endpoint authored in Subject Details while preserving the supplied hairstyle above it.
- Where long hair runs through the lower edge of Image 2, treat that edge as the reference crop. Continue the visible strands seamlessly along the Body pose to the explicit endpoint and shape in Subject Details. Keep naturally hidden hair out of view.
- Continue the established hairstyle naturally across the necessary shoulders, back and clothing, with correct overlap and perspective. Hair may cover those surfaces without changing underlying body geometry or clothing design. Preserve the supplied hair length outside the authored lower-hair completion. Keep short hairstyles short.
- Preserve the supplied rendering style and detail; do not broadly repaint or reinterpret either source.

# Subject Details

{{CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS}}

{{CHARACTER_ASSEMBLY_GENERAL_INSTRUCTIONS}}

{{CHARACTER_ASSEMBLY_VIEW_INSTRUCTIONS}}

{{VIEW_INSTRUCTION}}

{{ASSEMBLY_STYLE_INSTRUCTION}}

# Constraints

Do not redirect the gaze, change head scale, alter body geometry, mirror the requested view, or redesign the neck, shoulders, hairstyle or body. Limit reconstruction to the natural join and lower-hair completion explicitly authorized in Subject Details; do not expose features naturally hidden by hair.

Produce one character, one view, and one finished image—not a scene, collage, or multi-view sheet.
