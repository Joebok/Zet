# Character and Costume Template Mapping

This is a current-code map of the marked sections in `Character.md` and costume templates. “Compiler” means the section is selected or transformed into generated image-prompt text. LLM authoring and review can help write or revise template data, but those operations are called out separately where they clarify the path. Sections can be absent in older templates, and legacy Head Edit sections are included where the compiler still adapts them.

## Character.md

| Section | Workspace and view scope | Downstream use |
| --- | --- | --- |
| `BODY_DESCRIPTION_FACTS`, `BODY_DESCRIPTION_VIEW_OVERRIDES`, `BODY_DESCRIPTION_VIEW_SUPPRESSION` | Body Reference; all body views, with tagged/view notes conditioned to the requested view. Character Asset Container also reviews and edits body description sections. | **Compiler** includes applicable text in Body Reference prompts. |
| `BODY_REFERENCE_CHARACTER_REQUIREMENTS` | Body Reference; all views. | **Compiler** includes it in the image prompt. |
| `BODY_REFERENCE_FITMENT_OVERRIDE` | Body Reference; all views. | **Compiler action** uses it to replace default fitment clothing. Empty uses the phase/presentation default, while `none` omits fitment clothing. |
| `HEAD_EDIT_DESCRIPTION`; legacy `HEAD_EDIT_FRONT_DESCRIPTION`, `HEAD_EDIT_VIEW_OVERRIDES` | Head Image Edit; conditioned by requested head view. | **Compiler** includes the applicable description in the image prompt. Legacy sections are adapted into the canonical description. |
| `HEAD_EDIT_PRESERVE` | Head Image Edit; requested head views. | **Compiler** includes applicable preservation text in generation prompts. |
| `HEAD_EDIT_REFERENCE_GUIDANCE`, `HEAD_EDIT_EXPRESSION_GUIDANCE` | Head Image Edit; optional, with authored view tags applied. | **Compiler** includes applicable text in the image prompt. |
| `HEAD_EDIT_PHASE_CHANGES` | Head Image Edit phase-change operation; FRONT only. | **Compiler** includes it for that operation. |
| `HEAD_EDIT_LONG_HAIR_CROP` | Head Image Edit framing behavior. | **Compiler action** converts the yes/blank setting into framing guidance. The value itself is not emitted as prompt prose. Assembly requirements own the hair endpoint. |
| `HEAD_EDIT_REVIEW_CRITERIA` | Head Image Edit; conditioned by requested head view. | **Review only**. It informs candidate assessment, not the image-generation prompt. |
| `CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS`, `CHARACTER_ASSEMBLY_GENERAL_INSTRUCTIONS`, `CHARACTER_ASSEMBLY_VIEW_INSTRUCTIONS` | Character Assembly; all views, with view notes conditioned by body orientation. | **Compiler** includes applicable text in the image prompt. |
| `EXPRESSION_DESCRIPTION_FACTS`, `IDENTITY_PRESERVATION_CORE`, `IDENTITY_PRESERVATION_FACE`, `IDENTITY_PRESERVATION_EYES`, `IDENTITY_PRESERVATION_HAIR`, `IDENTITY_PRESERVATION_EARS`, `NEGATIVE_GUIDANCE_EXPRESSION` | Expression workspace; applicable feature guidance conditioned by view. | **Compiler** inserts applicable sections into Expression prompts. |
| `SCENE_CHARACTER_IDENTITY` | Image Inventory inherited identity metadata for relevant character images. | **Data only**. It supplies inherited identity text on Inventory records. I found no downstream compiler prompt or LLM description request consuming this section. |
| `SCENE_CHARACTER_ANCHORS` | No active prompt workspace found. | **Dead end in current runtime**. It remains recognized by onboarding compatibility code, but no active consumer was found. |

Character Wizard and template-edit/revision tools can read or write relevant character sections. That authoring path does not make every section prompt content: the compiler selection above determines what enters image prompts.

## Costume templates

| Section | Workspace and view scope | Downstream use |
| --- | --- | --- |
| `COSTUME_DESCRIPTION_FACTS` | Costume-Dressing and Outerwear combinations; all views. | **Compiler** includes garment facts in the Dressing prompt. Costume Wizard interviews (overview, upper, lower) and writes the resulting facts into this section. |
| `COSTUME_DESCRIPTION_VIEW_OVERRIDES`, `COSTUME_DESCRIPTION_VIEW_SUPPRESSION` | Costume-Dressing and Outerwear combinations; tagged for the requested body view. | **Compiler** includes applicable view-specific guidance. Wizard review can propose refinements, while the section remains authored view guidance. |
| `EQUIPMENT_JEWELRY_PROPS_FACTS`, `EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES` | Costume-Dressing; all views for stable items, with view notes conditioned per view. For Outerwear, these roles are mapped to the `COSTUME_OUTERWEAR_EQUIPMENT_*` prompt roles. | **Compiler** includes applicable item facts and view notes. Costume Wizard’s equipment interview authors the facts. Empty or irrelevant equipment can be suppressed during compilation. |
| `COSTUME_OUTERWEAR` | Outerwear combinations; all requested views. | **Compiler** includes added-garment design and reusable layer instructions. It is used for Outerwear templates, not ordinary costume templates. Costume Wizard’s Outerwear interview authors it. |
| `COSTUME_OUTERWEAR_FITMENT` | Outerwear combinations; view-conditioned. | **Compiler** includes applicable fit/placement adjustments. This section is reserved for layered use and is not ordinary Costume Wizard output. |
| `COSTUME_OUTERWEAR_EQUIPMENT_FACTS`, `COSTUME_OUTERWEAR_EQUIPMENT_VIEW_OVERRIDES` | Outerwear combinations; all views / view-conditioned notes. | **Compiler roles** populated from the standard Equipment sections when compiling a layered combination. These are role names in the prompt, not separate authoring sections in the shared template. |
| `COSTUME_IDENTITY_RULES` | Expression workspace when a selected costume is in scope; also available through character-source context. | **Compiler** inserts it into Expression prompts. It does not enter ordinary Costume-Dressing prompts. |
| `SCENE_COSTUME_IDENTITY` | Image Inventory inherited costume metadata for relevant images. | **Data only**. It supplies inherited costume text on Inventory records. I found no downstream compiler prompt or LLM description request consuming this section. |
| `SCENE_COSTUME_ANCHORS` | No active prompt workspace found. Costume Wizard derives and saves it from overview facts. | **Dead end in current runtime**. It is written by the Wizard but no active reader was found. |

The shared template also has `Footwear` and `Footwear Contact` metadata fields outside the marked sections. Costume-Dressing compilation uses footwear/contact information in the prompt, with view-specific contact handling. The Costume Wizard derives these fields from the lower-body interview.

## Costume-Dressing boundary

The Dressing compiler loads `Character.md` as shared source data, removes its `COSTUME_*` and `EQUIPMENT_JEWELRY_PROPS_*` sections, then loads the selected costume file. So `Character.md` prose does not directly enter Costume-Dressing prompts. Character appearance can still carry through visually in the required Character Assembly image reference.

