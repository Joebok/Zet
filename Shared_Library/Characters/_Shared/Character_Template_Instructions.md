# Character Template Instructions

Use this manual when an existing character design and one or more approved images are being converted into `Character.md`. Write for an image-generation system, not for a reader of fiction.

## Rules for the whole file

Character templates group Body Description and Character Assembly under one
boundary pair per subject. Preserve the `### General`, `### View notes`, and
`### Avoid` role headings inside Body Description. Assembly uses `### Requirements`,
`### General`, and `### View notes`. Each role has independent view/domain defaults.
Keep controls within the role they govern. The compiler exposes the original
logical section names documented below, so generation, analysis and review retain
their existing inputs. Role headings and the brief editing guide are not emitted.
Use level-four headings for any additional headings within a role.

Head Edit sections remain separate because text generation, source edits, phase
changes and review use different combinations of their content. Older templates
remain readable; convert current masters with the reviewed migration tool rather
than editing saved job inputs or old proposal evidence.

- Preserve every `ZET:BEGIN` and `ZET:END` marker exactly. Do not add, remove, rename, or reorder markers.
- Preserve the metadata field names. Fill Character Name, Character Phase, Species, and Gender Presentation. Leave the style fallback blank unless the universe has no canonical style and the operator supplies a fallback.
- Use short, direct visual facts and imperatives. Prefer one observable fact per bullet.
- Do not write biography, motivation, personality, scene action, atmosphere, or decorative narrative.
- Separate observation from inference. If a fact is uncertain, state the uncertainty narrowly or leave an optional section empty; never invent a defining feature.
- Record canonical sides as `anatomical-left` or `anatomical-right`; generation prompts resolve these to screen-left/screen-right in front and back views, and near-side/far-side in three-quarter and profile views.
- Mark a side-dependent line with `<!-- ZET:SPATIAL asymmetry -->` for geometry such as hair mass or sweep, or `<!-- ZET:SPATIAL fixed -->` for a physical identity feature. Put the annotation after any leading view tag.
- Fixed-feature annotations require an explicit view tag or section `ZET:VIEW_DEFAULT`. Use `state=partial`, `state=occluded`, or `state=hidden` when that visible-state instruction applies to the tagged views. Split facts with different visibility into separate bullets.
- Do not use bare left/right in spatial facts. Keep facing direction separate from side placement; a front-left three-quarter view faces screen-left while its anatomical-left side is near.
- Put stable facts in `*_FACTS`; put view-dependent visibility, overlap, or silhouette information in `*_VIEW_OVERRIDES`.
- Begin view-dependent bullets with comma-separated view tags such as `* [f,fr] ...`; untagged facts intentionally apply to all views.
- Use `<!-- ZET:VIEW_DOMAIN head -->` or `body` inside a marked section when its line tags should use the head or body orientation. Costume sections use `body`.
- Use `<!-- ZET:VIEW_DEFAULT face_visible -->` to set a section default, `[all]` to restore all views on one bullet, and `<!-- ZET:CANON_ONLY -->` for documentation that must never reach generation prompts.
### Body-Reference Fitment Override

Use this optional section in `Character.md` when a character phase needs different technical clothing in Body-Reference images. The compiler selects the normal Youth, adult feminine, adult masculine, or Default fitment when the marked section is absent, empty, or whitespace-only. The compiler treats `none` as a control value only when it is the entire section body, ignoring surrounding whitespace and letter case. It omits the Fitment clothing heading and clothing instructions in that case.

Use these exact heading and markers. Put the override text between the markers. Leave the space between them empty to keep the default.

```markdown
## Fitment Override

<!-- ZET:BEGIN BODY_REFERENCE_FITMENT_OVERRIDE -->
<!-- ZET:END BODY_REFERENCE_FITMENT_OVERRIDE -->
```

For custom clothing, write the complete desired fitment instructions inside the markers. They replace the whole compiler default.

```markdown
## Fitment Override

<!-- ZET:BEGIN BODY_REFERENCE_FITMENT_OVERRIDE -->
- Matte charcoal sleeveless top.
- Matching fitted shorts.
- No footwear or additional garments.
<!-- ZET:END BODY_REFERENCE_FITMENT_OVERRIDE -->
```

To omit fitment clothing, use only `none` inside the markers.

```markdown
## Fitment Override

<!-- ZET:BEGIN BODY_REFERENCE_FITMENT_OVERRIDE -->
none
<!-- ZET:END BODY_REFERENCE_FITMENT_OVERRIDE -->
```

Existing Character.md files without this section remain valid and keep the compiler default. Add the marked section to an older template only when an override is needed. The defaults are Youth for any youth phase, adult feminine or masculine for recognized adult phases, and Default for Elder and every other phase.

## View visibility tags

The current compiler accepts the following groups. These constrain visibility; they do not change the requested camera angle. Body and head orientations can differ, so use an explicit domain for facial/hair facts and costume/body facts.

| Tags | Intended visibility |
| --- | --- |
| `all`, `frontish`, `rearish`, `profiles` | All views; front and front quarters; back and back quarters; the two profiles |
| `front_3q`, `back_3q`, `three_quarter` | Front quarters; back quarters; all four quarters |
| `leftish`, `left_side`, `near_left` | Front-left quarter, left profile, back-left quarter |
| `rightish`, `right_side`, `near_right` | Front-right quarter, right profile, back-right quarter |
| `face_visible`, `both_eyes_visible`, `single_side_face` | Front, front quarters and profiles; front and front quarters; profiles |
| `rear_head_visible`, `near_ear_visible` | Back and back quarters; quarters and profiles |
| `front_torso_visible`, `rear_torso_visible` | Front/back and their respective quarters, plus both profiles |
| `front_costume_visible`, `rear_costume_visible` | Front/back and their respective quarters, excluding profiles |
| `far_left_3q`, `far_right_3q` | Right quarters / left quarters, where the corresponding anatomical side is farther away |

Individual views also accept `f`, `fl`, `pl`, `bl`, `b`, `br`, `pr`, `fr` or the explicit canonical view tokens (case-insensitive), such as `FRONT` and `BACK_LEFT_3_4`. Example: `* [head:both_eyes_visible] Both eyes remain visible.` Give profile and rear visibility their own bullets rather than forcing facial details into every view. The authoritative definitions are in `zet/services/view_conditioning_service.py`; local template-improvement requests and exported compiler guides derive their group list from that parser.

When improving an existing template, preserve its design and change only the requested rules. Use selected images or Luna's first-ranked representative per view; use observations to distinguish recurring defects from random failures in discarded candidates. Correct reference-angle contamination through reference selection rather than increasingly forceful prose.

## Metadata

Metadata identifies the character and selects global behavior. Character Phase controls phase-specific assets and technical modesty. Gender Presentation affects modesty only for phases containing `adult`. Canonical Art Style is a fallback; the selected universe owns the active local rendering style. Keep identity facts independent of medium, linework and shading conventions. Describe distinctive facial proportions explicitly rather than using anime or photographic style labels as identity. Describe supported material construction and texture without inventing scars, wear or decorative detail.

Use the same granular visibility controls as costume authoring: one independently taggable fact per bullet, `head` or `body` domains, and visibility groups such as `[head:face_visible]`, `[head:rearish]` and `[body:front_torso_visible]`. A stable fact is not necessarily visible in every view. Preserve recognizable geometry without requiring hidden features to face the camera or freezing incidental rendering strokes.

Enter optional body measurements as feet and inches (for example, `5 ft 8 in` or `5' 8\"`). Use measured standing barefoot height for 3D character scale; eye height, shoulder width, and body depth refine camera and pawn previews. Leave unknown measurements blank rather than estimating them from prose.

## Body sections

### `BODY_DESCRIPTION_FACTS` — required

Used by body-reference. Record stable build, proportions, height impression, torso, shoulders, waist, hips, limbs, hands, feet, skin, and silhouette. Exclude face, hair, costume, pose, camera direction, and fitment clothing.

### `BODY_DESCRIPTION_VIEW_OVERRIDES` - optional per-view refinements

Used by body-reference. Add tagged bullets only where body visibility, overlap, or silhouette changes by view. Keep positive construction details in `*_VIEW_OVERRIDES`; reserve `BODY_DESCRIPTION_VIEW_SUPPRESSION` for anti-drift guidance.

## Head and hair sections

### Head-reference framing

When refining framing, write a concrete crop for the Head-Image Edit.
Follow the pipeline's requested camera,
head alignment, and gaze. Keep incidental costume, scenery, and body pose out
of the instructions.

- For short or nape-length hair, center the head, keep the full crown and
  hairstyle in frame, and include the jaw and ears where visible. Set the lower
  edge near the base of the neck, with at most a sliver of shoulder.
- For hair that continues past the shoulders, set `HEAD_EDIT_LONG_HAIR_CROP` to
  a single plain line containing `yes`. Head Image Edit shows the whole head, neck
  and shoulder tops. Visible long strands continue through the crop, with the
  shoulder angle matching the head. Keep endpoint and hem design out of Head
  description, preservation and review prose. Put the final length, shape and
  overlap in Character Assembly Requirements.
- Leave the crop section empty to clear the setting. An omitted section keeps the
  default framing with the crop off. Keep this setting phase-wide, without bullets, view tags, or
  prose inside the section. If the length is uncertain, confirm that the hair
  continues past the shoulders before setting it.
- On a template without the setting, add this block immediately after the
  `HEAD_EDIT_PRESERVE` end marker.

```markdown

## Crop Hair That Continues Past the Shoulders

<!-- ZET:BEGIN HEAD_EDIT_LONG_HAIR_CROP -->
yes
<!-- ZET:END HEAD_EDIT_LONG_HAIR_CROP -->
```

## Expression and identity sections

### `EXPRESSION_DESCRIPTION_FACTS` - optional for starter templates

Used by expression generation. Describe how expressions appear on this face: normal intensity, crease behavior, mouth range, eyebrow behavior, and features that must remain recognizable. Do not prescribe one specific expression.

### `IDENTITY_PRESERVATION_CORE` - optional for starter templates

Used by expression and character-source workflows. List the few highest-priority traits whose loss would make the result a different person.

### `IDENTITY_PRESERVATION_FACE`, `IDENTITY_PRESERVATION_EYES`, `IDENTITY_PRESERVATION_HAIR`, `IDENTITY_PRESERVATION_EARS` - optional for starter templates

Used by expression generation. Give concise preservation constraints for the named feature only. Avoid repeating the full description; state what must not drift when expression changes.

### `SCENE_CHARACTER_IDENTITY` - optional for starter templates

Used by scene building. Provide a compact, complete identity summary sufficient to keep the character recognizable in a multi-character scene. Include phase-defining age and species traits. Exclude camera view, scene action, costume, technical modesty, and pipeline instructions.

## Author character appearance

Use body facts for the character's build, proportions, and silhouette. Describe eye size, shape, and spacing in head facts and preserve those features in the eye preservation section. Carry essential features into Head-Image Edit's front description and preservation sections where applicable. Use view tags for visibility and keep occluded features hidden.

Describe the intended individual, including any deliberate idealization, weathering, or asymmetry. Ask about a consequential ambiguity and accept an unspecified answer. Use universe style as context for rendering technique. Put garment design in the costume template and staging in the individual image direction.

## Pipeline-specific character requirements

### `BODY_REFERENCE_CHARACTER_REQUIREMENTS` - optional for starter templates

Used only by body-reference. Include character-varying technical requirements that are not body facts, such as species-specific mannequin anatomy. Do not repeat global stance, background, fitment clothing, framing, or view instructions.

### `CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS` — optional

Used by character-assembly. Include only character-specific join or preservation exceptions. For lower-hair completion, explicitly name the endpoint on the assembled body (for example, mid-back below the shoulder blades), arrangement and silhouette. Assembly may extend cropped or prematurely terminated source hair to that endpoint with natural overlap over shoulders, back and clothing; it preserves underlying body geometry and clothing design. Without an explicitly authored endpoint, it preserves the supplied length, including short hairstyles. Do not author view names or orientation rules; assembly orientation comes exclusively from Zet's view configuration.

  ### `CHARACTER_ASSEMBLY_GENERAL_INSTRUCTIONS` and `CHARACTER_ASSEMBLY_VIEW_INSTRUCTIONS` — optional

  Use these for assembly changes extending beyond the head reference, including long hair and cited detail images. Keep general instructions limited to the authored change and its visual landmark. In view instructions use `<!-- ZET:VIEW_DOMAIN body -->` and tagged bullets such as `[f]`, `[fl,fr]`, `[pl,pr]`, `[bl,br]`, and `[b]`. State visible results directly. An applicable `{{LIB:REF:key}}` supplies detail for that cited instruction in active Character Asset Container Assembly. The matching head supplies face and hairstyle identity; the body supplies pose, anatomy, and clothing.

  ### `NEGATIVE_GUIDANCE_EXPRESSION` - optional for starter templates

Used by expression generation. List character- or phase-specific identity drift to prevent while changing expression. Keep costume rules in the costume template.

## Final completeness check

Verify that metadata is filled, every required section contains useful content, view tags use documented tokens, the transform section is either complete or empty, head-image text is body-free, anatomical sides are unambiguous, no technical modesty or stale orientation text was added, uncertain facts were not invented, and every marker is unchanged.


## Independent Head-Image Edit authoring

Head-Image Edit uses the HEAD_EDIT_* sections. DESCRIPTION, PRESERVE and REVIEW_CRITERIA are required. DESCRIPTION holds head and hair facts for all requested views; bracket tags scope individual lines. Untagged lines apply to every view. PRESERVE contains concise geometry, hair attachment/length and material constraints for source-backed edits. REFERENCE_GUIDANCE binds applicable universe LIB:REF images and explains the transferred feature and excluded material, identity, camera and background. Never assume a tag name proves anatomy is correct. EXPRESSION_GUIDANCE applies only to visible features. PHASE_CHANGES is opt-in for uploaded FRONT inputs. REVIEW_CRITERIA describes visible acceptance, including intentional occlusion.

Put head and hair facts, including view-specific visibility, in
`HEAD_EDIT_DESCRIPTION`. Tag FRONT-only details `[f]` and other scoped facts with
the applicable head-view tags. Each tag scopes only its own line; it does not
cancel a separate untagged fact elsewhere. Keep camera and crop policy in the
compiler-owned instructions. In `HEAD_EDIT_REVIEW_CRITERIA`,
state the visible framing checks, such as a complete crown and a lower edge at
the base of the neck for short hair.

Use one primary edit canvas, zero for text-only FRONT, followed by optional scoped guides. FRONT independently anchors every base side/rear view. Selected BACK can guide a separate rear-quarter hair finishing attempt; do not combine this with initial rotation or automatically adopt it. Do not mirror the opposite side or force hidden eyes into view. When the long-hair crop setting is on, let visible hair continue through the crop. The Character Wizard fills DESCRIPTION, PRESERVE, and REVIEW_CRITERIA on creation so Head-Image Edit can compile. Other pipelines do not require those sections.
