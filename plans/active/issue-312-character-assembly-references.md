# Character Assembly inventory references

Status: active, implementation in progress

Related issue: [Zet #312](https://github.com/Joebok/Zet/issues/312)

## Goal

Let an active Character Assembly board use an approved Inventory image cited in
`Character.md` to preserve a specific detail. Kythera's artificial iris image
should be attached whenever the authored line applies. The matching published
Body Reference and Head Image Edit remain the primary assembly inputs.

## Current behavior

- [The Assembly compiler](../../Scripts/Run_Character_Assembly_Jobs.py) keeps the
  body and head in local mode, strips embedded image tags from selected prose,
  and tells the model to use only those two images. The traditional branch
  already uses the shared supplemental resolver.
- [The template layout](../../zet/services/character_template_layout_service.py)
  maps the grouped Assembly headings to logical sections. [View conditioning](../../zet/services/view_conditioning_service.py)
  supplies no default orientation domain for those sections. In a disposable
  compiler preview using the issue's exact General bullet, both FRONT and BACK
  emitted the iris instruction and had only two declared inputs. Adding an
  explicit `body:` domain filtered BACK correctly, while FRONT still lost the
  image. This reproduces both problems in a development fixture.
- [The tag resolver](../../Scripts/Auxiliary_Resource_Tags.py) and
  [EntityLibraryService](../../zet/services/entity_library_service.py) already
  resolve an active `LIB:REF` key to an approved image in the selected universe.
  [The static prompt renderer](../../Scripts/Build_Static_Final_Prompt.py) can
  replace inline tags with ordered citations. [Dressing](../../Scripts/Run_Costume_Dressing_Jobs.py)
  already uses its Qwen marker option for local generation.
- [The container service](../../zet/services/character_asset_container_service.py)
  passes compiler references through preview and candidate preparation, snapshots
  their bytes and order, and submits the saved request. The Qwen profile used by
  Assembly already binds ordered inputs through the tenth image.

## Desired behavior

- For `* [f,fl,fr,pl,pr] Preserve artificial irises shown in the reference image: {{LIB:REF:kythera.iris}}.`
  under Assembly General, FRONT, both front quarters and both profiles bind the
  approved iris image after the body and head. The three rear views omit both
  the iris instruction and its image. Untagged Assembly instructions remain
  applicable across views. Explicit domains still take precedence.
- A tagged view identifies the third attachment in the prompt, dependency
  manifest, preview, frozen request and queued render. Additional applicable
  keys follow in stable first-mention order. Repeated citations to a key use one
  attachment and the same index. Body and head keep indexes 1 and 2.
- The extra image guides the cited detail. Body still governs pose, framing,
  clothing and geometry. Head still governs identity, gaze, expression and
  hairstyle, with explicitly authored detail exceptions such as the iris.
- A missing or inactive key, an ineligible asset, or missing or out-of-universe
  image bytes produce an actionable error naming the applicable tag before
  a new job is queued. An out-of-view reference does not affect the current view.
- Draft and Final use the same reference contract. Review shows the captured
  image, Retry reuses its original frozen input, and older finished candidates
  can still be selected and locked after a current reference changes.

## Impact and constraints

The Assembly compiler owns authored reference policy. The shared view conditioner
owns applicability for both compilation and template analysis. The container
services use the compiler output as the ordered input contract. The existing
Inventory catalog, candidate schema, render settings, queue ownership, locking,
and publication transaction cover this change.

The scope is current Character Asset Container Assembly and its render and
template previews, using the modern `LIB:REF` syntax. Keep traditional and
retained batch callers on their existing attachment policy. Preserve the
ranking-only selected FRONT comparison. Use the established Qwen ten-input
limit, including body and head, with an actionable preparation error and no
truncation. Existing finished images retain their captured prompt and references.

## Implementation packets

### WP1 - Apply Assembly view tags

- Dependencies are none.
- Update logical Assembly section defaults in [view_conditioning_service.py](../../zet/services/view_conditioning_service.py).
  Use the body orientation for unqualified view tags in Requirements, General
  and View notes. Keep explicit `head:`/`body:` and `ZET:VIEW_DOMAIN`
  overrides. The grouped headings and legacy logical section names share the
  same conditioner, including source-editor applicability.
- Acceptance covers the exact issue bullet under General across all eight views,
  one explicit domain override, and one untagged Assembly instruction.
- Validate with the disposable development-config compiler fixture using
  `python3 -B -` and inspect the retained source lines for included views.
- Status is complete.

### WP2 - Bind Inventory references in container Assembly

- Depends on WP1.
- Update [Run_Character_Assembly_Jobs.py](../../Scripts/Run_Character_Assembly_Jobs.py)
  and its active container entry points
  [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py)
  and [CharacterContainerTextPreviewService](../../zet/services/character_container_text_preview_service.py).
  Use one explicit compiler option for the active container policy so retained
  callers keep their established behavior. Collect modern tags from emitted,
  view-conditioned sections. Reuse the existing logical-reference resolution and
  tag-to-citation renderer. Keep catalog identity on returned references, check
  resolved path containment, and handle repeated citations through the shared
  binding. If two keys point at the same image, both citations must resolve.
Use the Qwen ten-image limit at compilation with the input count that will
actually be sent.
- Update the Assembly prompt guidance in the compiler and
  [its task template](../../Config/Prompt_Templates/character_assembly_v2.md) as
  needed to scope supplemental images to their cited detail and keep preservation
  instructions consistent. Use Qwen's ordered image markers for local
  generation citations. Keep review language independent of render indexes when
  the review numbers evidence differently.
- Acceptance covers matching preview text, reference indexes, source map and
  manifest. Dedicated text-only previews stay non-renderable and use declared
  body/head roles. Candidate-based template previews use the governing template
  for the proposed compilation and keep the candidate's existing evidence frozen.
- Validate with a disposable per-view catalog fixture using `python3 -B -`.
  Cover no tag, repeated use, two different keys, missing/inactive or unavailable
  images, selected-universe isolation, and the ten-input boundary. Also check a
  missing required body/head still fails.
- Status is complete.

### WP3 - Verify the board and render contract

- Depends on WP2.
- Exercise the normal Character Asset Container route, candidate Review,
  [ImageProductionService](../../zet/services/image_production_service.py) and
  [Qwen workflow compiler](../../zet/services/comfyui_workflow_registry.py)
  using a disposable fixture and prepared results. Compare the inline citation to
  captured file bytes, manifest order and Qwen's third image binding. Exercise
  fresh Draft and Final preparation, one frozen Retry after changing the
  logical key, and one representative finished-image selection and lock.
  Check saved prompt review and Luna evidence describe the supplemental image
  without conflating render positions and review attachments.
- Run the maintained S2 regression with
  `npm.cmd run test:e2e -- --grep "character-to-costume"`. S2 covers ordinary
  two-input Assembly and published Assembly in Dressing. The disposable fixture
  covers the supplemental-reference path.
- Update the [prompt contract](../../Docs/COMPONENTS/PROMPTS.md),
  [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), relevant
  [authoring instructions](../../Shared_Library/Characters/_Shared/Character_Template_Instructions.md)
  and [code map](../../Docs/CODE_MAP.md). Mark the old two-image rule as historical
  for active containers. Record exact test results and review the diff with
  `git diff --check`.
- Status is complete.

## Validation and limits

Use isolated development config and prepared queue responses. The approved S2
scenario verifies the existing Assembly-to-Dressing and publication journey. The
eight-view disposable conditioning check verifies the issue's exact tag and
untagged instruction across every Assembly view. Python compilation and the
diff check passed. A separate disposable catalog-backed render transport check
was not run, so actual resolved Inventory attachment bytes and the Qwen request
binding remain unverified here. Visual fidelity on a new Kythera render requires
a separately requested dev render. No permanent tests were added.

## Progress and final results

Planning and implementation completed against `e4e6db3e`. The shared conditioner
now applies unqualified Assembly view tags to the body orientation. The active
container compiler resolves applicable Inventory tags after filtering and
preserves the body/head-first order while freezing references through the normal
candidate path. Retained batch calls keep their prior behavior. The prompt and
authoring documentation describe scoped supplemental detail inputs.

Validation passed with `python3 -B -m py_compile` for the four changed Python
modules, a disposable eight-view Python check using the issue's exact tag plus an
untagged instruction, the approved S2 scenario via
`npm.cmd run test:e2e -- --grep "character-to-costume"` (one passed), and
`git diff --check`. The actual catalog-to-Qwen transport path and render quality
remain unverified by a disposable request-capture check or dev render.
