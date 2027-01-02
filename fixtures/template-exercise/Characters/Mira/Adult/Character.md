# Character Image Template

Character Name: `Mira`
Character Phase: `Adult`
Species: `human`
Gender Presentation: `Feminine adult woman`
Canonical Art Style: ``
Standing Barefoot Height: ``
Eye Height: ``
Shoulder Width: ``
Body Depth: ``

---


## Editing this template

Keep section boundary comments and role subheadings unchanged. Inside a grouped
section, General contains stable facts, View notes contains visibility or overlap
details, and Avoid contains prohibitions. Each role has independent view defaults.
Write one visual fact or instruction per bullet. Untagged bullets use that role's
default; a leading tag such as [f], [rearish], or [all] limits or restores views.
Use head/body domains for the intended orientation, and anatomical-left/right for
side-dependent facts. Preserve spatial annotations, image references, and costume
render-mode annotations. Leave unsupported details empty. Camera, alignment, pose,
and reference-binding rules come from shared configuration and compiler services.
See the full Character Template Instructions and Costume Template Instructions in
Shared_Library/Characters/_Shared for tag groups, domains, spatial syntax and modes.


# Body Description

<!-- ZET:BEGIN BODY_DESCRIPTION -->
### General

* Beautiful adult feminine human with a fine-boned, slender, lithe build, an exceptionally narrow, tapered waist.
* Shoulders are wide relative to the hips, with a gently sloped line into the upper arms.
* [frontish,profiles] Small bust with distinct breast separation.
* The torso tapers from the ribcage to a distinctly narrow waist, then widens gradually through the hips; the abdomen is toned.
* [fl,fr,pl,pr,bl,br] Torso is slim with a pronounced, graceful lumbar S-curve and minimal gluteal projection.
* Arms are slender and lightly toned with subtle athletic definition, with small hands and long fingers.
* Hips are narrow relative to the shoulders, but tiny waist still shows the female curves of distinct hourglass figure.
* Legs are slender with softly rounded thighs, gently defined knees, and calves that taper toward narrow ankles.
* Feet appear small.
* Skin has a light olive tone.

### View notes

<!-- ZET:VIEW_DOMAIN body -->

### Avoid

<!-- ZET:VIEW_DOMAIN body -->
<!-- ZET:END BODY_DESCRIPTION -->

---

# Head-Image Edit

These sections are optional for existing pipelines. Author them before using Head-Image Edit.

## Description

<!-- ZET:BEGIN HEAD_EDIT_DESCRIPTION -->
<!-- ZET:VIEW_DOMAIN head -->

* [f] Beautiful adult feminine human with an oval, softly tapered face, defined cheekbones, and voluminous auburn hair swept smoothly back from the sides into a loose high updo, with a few delicate tendrils framing her face.
* [fl,fr,pl,pr] Beautiful adult feminine human with an oval, softly tapered face, defined cheekbones, and voluminous auburn hair swept smoothly back from the sides into a loose, sculpted bun at the back of the crown, with curled loops and a few delicate tendrils around her face and nape.
* [rearish] Beautiful adult feminine human with voluminous auburn hair swept smoothly back from the sides into a loose, sculpted bun at the back of the crown, with curled loops and a few delicate tendrils at the nape.
* [frontish,profiles] Her jaw is narrow and gently rounded at the chin.
* [face_visible] She has large, expansive, expressive almond-shaped azure-blue eyes and dark, softly arched brows.
* [frontish,profiles] Her nose is straight and narrow.
* [face_visible] Her mouth is small, with delicate, slim, understated muted rose-brown lips.
* Skin has a light olive tone.
* Her neck is slender.
* Her ears are mostly obscured by her hair.
<!-- ZET:END HEAD_EDIT_DESCRIPTION -->

## Preserve

<!-- ZET:BEGIN HEAD_EDIT_PRESERVE -->
<!-- ZET:VIEW_DOMAIN head -->

* Preserve her oval, softly tapered face and defined cheekbones, with a narrow, gently rounded jaw.
* Preserve her large almond-shaped azure-blue eyes, dark softly arched brows, straight narrow nose, and small muted rose-brown lips.
* Preserve her voluminous auburn updo, sculpted bun, curled loops, and delicate face-framing and nape tendrils.
* Preserve her light olive skin tone and slender neck.
<!-- ZET:END HEAD_EDIT_PRESERVE -->

## Reference Guidance

<!-- ZET:BEGIN HEAD_EDIT_REFERENCE_GUIDANCE -->
<!-- ZET:VIEW_DOMAIN head -->



<!-- ZET:END HEAD_EDIT_REFERENCE_GUIDANCE -->

## Expression Guidance

<!-- ZET:BEGIN HEAD_EDIT_EXPRESSION_GUIDANCE -->
<!-- ZET:VIEW_DOMAIN head -->



<!-- ZET:END HEAD_EDIT_EXPRESSION_GUIDANCE -->

## Phase Changes

<!-- ZET:BEGIN HEAD_EDIT_PHASE_CHANGES -->
<!-- ZET:VIEW_DOMAIN head -->



<!-- ZET:END HEAD_EDIT_PHASE_CHANGES -->

## Crop Hair That Continues Past the Shoulders

Enter `yes` in this section for hair that extends past the shoulders, or leave it
empty for the normal framing. Author the actual endpoint and hem shape under
Character Assembly Requirements.

<!-- ZET:BEGIN HEAD_EDIT_LONG_HAIR_CROP -->
<!-- ZET:END HEAD_EDIT_LONG_HAIR_CROP -->

## Review Criteria

<!-- ZET:BEGIN HEAD_EDIT_REVIEW_CRITERIA -->
<!-- ZET:VIEW_DOMAIN head -->

* Verify the face shape, cheekbones, jaw, eye shape and color, brows, nose, and lips against the authored description wherever visible.
* Verify the auburn updo and sculpted bun from front, profile, three-quarter, and rear views, allowing natural hair and ear occlusion.
* Report fully concealed features as not assessable.
<!-- ZET:END HEAD_EDIT_REVIEW_CRITERIA -->

# Character Assembly

<!-- ZET:BEGIN CHARACTER_ASSEMBLY_INSTRUCTIONS -->

### Requirements

<!-- Optional legacy assembly requirements. Keep authored changes limited to the
head/body join. Use the dedicated sections below for lower-hair completion and
view-specific silhouette. -->

### General



### View notes



<!-- ZET:END CHARACTER_ASSEMBLY_INSTRUCTIONS -->

---

# Expression

## Expression Guidance

<!-- ZET:BEGIN EXPRESSION_DESCRIPTION_FACTS -->

[Technical expression rules that apply across this character phase.]

Suggested fields:

* Neutral expression:
* Eye and brow behavior:
* Mouth behavior:
* Expression intensity limits:
* Forbidden expression drift:

<!-- ZET:END EXPRESSION_DESCRIPTION_FACTS -->

---

# Identity Preservation

## Core

<!-- ZET:BEGIN IDENTITY_PRESERVATION_CORE -->

Core identity anchors:

* `[Face shape anchor]`
* `[Eye color and eye shape anchor]`
* `[Hair silhouette anchor]`
* `[Ear shape/visibility anchor]`
* `[Body proportion anchor]`
* `[Costume silhouette anchor]`
* `[Signature item anchor]`

The rendered character must be recognizably the same person across views, expressions, outfits, and rendering passes.

<!-- ZET:END IDENTITY_PRESERVATION_CORE -->

## Face

<!-- ZET:BEGIN IDENTITY_PRESERVATION_FACE -->

Face preservation rules:

* Preserve `[specific face shape]`.
* Preserve `[specific eye shape/color]`.
* Preserve `[specific nose/mouth/chin relationships]`.
* Do not age the character up or down unless the task explicitly requests that phase.
* Do not replace the face with a generic fantasy/anime face.

<!-- ZET:END IDENTITY_PRESERVATION_FACE -->

## Eyes

<!-- ZET:BEGIN IDENTITY_PRESERVATION_EYES -->

Eye preservation rules:

* Preserve `[specific eye shape and color]`.
* Preserve `[iris, pupil, highlight, and eyelid characteristics]`.
* Do not change eye size, spacing, color, or characteristic gaze unless the task explicitly requires it.

<!-- ZET:END IDENTITY_PRESERVATION_EYES -->

## Hair

<!-- ZET:BEGIN IDENTITY_PRESERVATION_HAIR -->

Hair preservation rules:

* Preserve `[canonical haircut / silhouette / length / texture]`.
* Preserve `[face-framing behavior]`.
* Preserve `[asymmetry, if any]`.
* Do not make the hair curly, overly long, overly short, or generically styled unless the task explicitly requests a variant.

<!-- ZET:END IDENTITY_PRESERVATION_HAIR -->

## Ears

<!-- ZET:BEGIN IDENTITY_PRESERVATION_EARS -->

Ear preservation rules:

* Preserve `[ear shape]`.
* Preserve `[ear tip visibility expectations]`.
* Do not hide both ears when the requested view should show at least one ear or ear tip.
* Do not make ears round/human unless the character phase explicitly requires it.

<!-- ZET:END IDENTITY_PRESERVATION_EARS -->

---

# Scene Rendering

## Scene Character Identity

<!-- ZET:BEGIN SCENE_CHARACTER_IDENTITY -->



<!-- ZET:END SCENE_CHARACTER_IDENTITY -->

---

# Body Reference

## Character Requirements

<!-- ZET:BEGIN BODY_REFERENCE_CHARACTER_REQUIREMENTS -->

Rendering priorities:

* `[Character-specific technical requirements for the body reference.]`

<!-- ZET:END BODY_REFERENCE_CHARACTER_REQUIREMENTS -->

## Fitment Override

<!-- ZET:BEGIN BODY_REFERENCE_FITMENT_OVERRIDE -->
<!-- ZET:END BODY_REFERENCE_FITMENT_OVERRIDE -->

---

# Expression Negative Guidance

## Negative Guidance

<!-- ZET:BEGIN NEGATIVE_GUIDANCE_EXPRESSION -->

### General

Avoid:

* Wrong age phase.
* Wrong species markers.
* Incorrect body type.
* Incorrect hair length or texture.
* Missing signature silhouette.
* Incorrect eye color.
* Incorrect left/right equipment placement.
* Overly ornate redesign unless requested.
* Unrequested costume changes.
* Unrequested weapons or props.
* Dramatic pose when a technical pose is requested.
* Narrative acting when a neutral reference is requested.

### Phase-specific

[Add task-specific avoid rules here.]

Examples:

* For body-reference: avoid facial emotion, costume details, dramatic scene lighting.
* For costume-fitment: avoid changing body proportions to fit the costume.
* For turnaround: avoid pose variation between views.
* For expression sheets: avoid changing identity to exaggerate expression.

<!-- ZET:END NEGATIVE_GUIDANCE_EXPRESSION -->
