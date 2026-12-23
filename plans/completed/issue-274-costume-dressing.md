# Costume dressing fidelity

[Zet #274](https://github.com/Joebok/Zet/issues/274) | Complete | Ready for review

## Decision

Use fashion terminology selectively as an authoring aid. Keep one clear physical target for each important edge, fit and layer, then specify what changes with the view. Prioritize visible construction and continuity in review. Keep all mode defaults and reference paths. Do not install a classifier, translate templates automatically, or prescribe Combined for every outfit.

[Fashionpedia](https://fashionpedia.github.io/home/) organizes apparel into categories, parts and attributes for segmentation and classification. That is useful for asking which part a modifier describes. Its [dataset](https://fashionpedia.github.io/home/Fashionpedia_download.html) and [API](https://fashionpedia.github.io/home/Model_and_API.html) do not establish which words Qwen follows, where this character's hem belongs or what is hidden around a turn. Use ordinary terms when they reduce ambiguity. No imported ontology, runtime lookup, new fields or additional model pass.

## Evidence and limits

Local review at 35af0950. Reopen issue-274-evidence/views.csv by character, costume, variant and view, then join selected_id or pipe-separated candidate_ids to candidate_inventory.csv for prompt and image_path. A is original, B fashion, C anatomical, D combined. All 544 selections resolve to files with distinct recorded hashes. I compared reduced previews from those files for both characters across A-D and available D Rotate, BACK for Foundry, Long Vest, Tunic, Solstice, Crop and Canonical, FRONT for the same set replacing Foundry and Vest with Harbor and Iris. I also compared all four retained Foxy D BACK candidates for Vest, Tunic, Solstice and Canonical. These are visual checks of large features, not a full rescore.

- Both original Foundry backs show paired pocket flaps. All six B/C/D backs lack visible flaps. Both original Long Vest backs expose the inner outfit. All six B/C/D backs show a closed coat. Foxy's A names lining and inner neckline globally. B-D describe the exposed rear panel explicitly. Shared visibility edits are the strongest practical lead. The comparison cannot assign credit to vocabulary alone.
- Both original Crop skirts fall below the knee from behind. B-D shorten them, sometimes well above the knee. A includes midi. B already says just above knee. Score the free top edge, waistband and skirt edge separately. Neither extra synonyms nor a shorter skirt establish overall success. Iris fronts already cluster near knee length. Keep these as a control. Harbor sleeve length varies even when the general shirt silhouette survives.
- Foxy D Tunic BACK explicitly says image right. The selected fourth slot drops on image left. None of the four clearly delivers the requested below-right-knee point. Foxy C Tunic FRONT and BACK lose the underlying sleeves. Distinguish a sleeveless outer piece from the sleeves beneath. Solstice fronts vary in shoulder side and whether drape and fan join. In Foxy D BACK the selected second slot separates them, while slot one puts the fan on the drape side. Do not treat every selection as a failure.
- Foxy D Canonical BACK shows a center opening in all four slots despite continuous-drape wording. A and B selected backs look continuous. Review cannot recover an absent solution. Compare conditioning before adding more prohibitions. Long Vest closure also does not guarantee calf length.
- Rotate preserves the selected closed Vest and plain Foundry backs but does not consistently restore Tunic length. All four Foxy paired FRONT hashes differ. BACK uses BACK_LEFT_3_4 instead of FRONT. Mode, reference and starting outfit vary together. No controlled no-reference comparison or matched repeats. No winner or Qwen-specific vocabulary effect established.

Do not aggregate observation text as labels. Tsaeytte A Foundry BACK is described as a pink skirt in profile, yet the selected file shows the mustard jumpsuit. The evidence README documents missing detail and uneven inspection. Only 261 current selections carry the prior selected-image review label. CSV rank matches one-based board position for 538/544 selections. FittingRoomService selects luna_review.entries[0] at run time. Without matching review records and later selection history, infer no Luna error rate from rank. Exclude missing images, hidden traits and pattern continuity.

## Architecture and pending Luna packets

Use existing template facts for stable construction, tagged lines for visible differences, resolved sections for review and captured bindings for reference roles. No parser guessing garment semantics. Keep existing source authority, private fit isolation, outerwear occlusion, review schemas, locks, frozen retries, provenance and ordered inputs. No selection gate, migration, extra polling or automatic rewrites. Paths below are relative to zet/services unless qualified.

### 1. Give costume authors one shared rule set

No dependencies. Inspect llm_skill_service.py and Config/LLM_Skills/reference-visibility/SKILL.md. Reuse existing visibility guidance. Scope the extra wording to costume drafting and editing via existing role/context selection. Keep unrelated head, body and Minor Character prompts unchanged. Wire costume_wizard_service.py and costume_wizard_sections.py at general drafting and evidence review. Keep extraction factual and general sections angle-free.

Use a familiar cut plus a visible consequence when supported, e.g. loose boxy tee hanging away from waist, sleeve edge at elbow. Preserve deliberate fantasy wording. Resolve conflicting lengths from explicit direction or flag uncertainty through existing feedback. Never invent a measurement. Identify the layer owning each sleeve, opening and hem. Check a disposable Wizard request capture for those distinctions, no view tags in general facts, and unchanged extraction. Run python3 -B -m py_compile zet/services/llm_skill_service.py zet/services/costume_wizard_service.py zet/services/costume_wizard_sections.py.

### 2. Apply the same guidance to corrections

Depends on 1. Trace character_container_template_service.py for Dressing and private Fitting Room, local_template_revision_service.py, local_prompt_improvement_service.py and local_costume_post_render_service.py for applicable local calls. Reuse the profile from 1 and existing CostumeAdjustmentCriteriaService where already supplied. No cross-workspace reads.

Check global facts for leakage before adding a view override. Keep exposed cuffs and hems global where appropriate. Move lining to visible angles and describe the rear surface positively. Keep wearer sides stable, avoid fixed screen sides across angles. Compare evidence only where visible. Distinguish contradictory source, repeated miss, reference conflict and isolated outlier. Recommend no edit when the target is already clear and evidence insufficient. Preserve operator direction and scoped replacement validation. Inspect disposable text-only and candidate requests for Vest and Tunic, including a private fit, unchanged original and no invented hidden details. Run git diff --check.

### 3. Clarify the active compiler paths

Depends on 1. Inspect Scripts/Run_Costume_Dressing_Jobs.py (_dressing_edit_task and generated reference guidance), Config/Prompt_Templates/costume_dressing_v2.md and costume_rotation_v1.md. Reuse costume_mode_conditioning_service.py and existing view cues. Edit each instruction at one owner only. Current prompts already preserve ease and target pose. Replace vague or repeated language where needed, keeping prompt length comparable.

- FRONT and doll-dressing-no-ref rely on authored fit and visible landmarks on the canvas. Never imply a dressed reference where absent. Preserve assigned design inputs.
- doll-dressing-ref uses the dressed source for consistent cut, length and placement relative to the wearer. Target view controls exposed surfaces. An opening stays on its authored face.
- Rotate keeps image 1 as target canvas and image 2 as dressed continuity. Preserve wearer-side placement around the turn and layer boundaries. Do not activate the unused reverse-order rotation_instruction helper.

Validate with disposable compile previews for FRONT, profile, rear quarter and BACK across applicable modes plus one layered example. Compare before/after text, ordered markers, omitted hidden features, review_requirements from character_container_prompt_service.py and unchanged frozen retry. Run python3 -B -m py_compile Scripts/Run_Costume_Dressing_Jobs.py. No change to legacy v1 or reference selection.

### 4. Make Luna explain visible trade-offs

Depends on 2 and 3. Update costume criteria in character_asset_container_service.py for base and outerwear. Keep local_image_ranking_service.py transport and fitting_room_service.py winner selection intact. Use resolved requirements when available. Check orientation and identity, then visible layer coverage, side, independent edges, ease and continuity before aesthetic tie-breaks. Mention the decisive visible miss in existing review text even for the best available candidate. Skip obscured or unspecified traits. Do not claim prompt fidelity when requirements are missing.

Capture disposable review requests for Solstice alternatives and the all-miss Tunic set. Verify attachment roles, unchanged schema, identical non-costume criteria, first-entry selection and no new blocking state. Run git diff --check. Prompt inspection alone cannot prove model judgment.

### 5. Verify outcomes and document limits

Depends on 1-4. Update Docs/COMPONENTS/PROMPTS.md, Docs/COMPONENTS/LOCAL_CHARACTERS.md and Docs/COSTUME_WIZARD_GUIDE.md where behavior changes. Run npm run test:e2e and git diff --check. tests/e2e/workflow-costume-wizard.spec.mjs covers Wizard workflow and handoff. The baseline does not establish visual quality or ranking accuracy.

Use Docs/DEV_ENVIRONMENT.md and AI_Proxy only for a bounded disposable dev comparison after approval. First replay the two review sets from packet 4 with old/new criteria and identical attachments. Then compare old/new compiler on a fixed Vest BACK and Tunic BACK with identical source inputs. Separately compare plain landmark wording with the same wording plus one cut term on Crop FRONT. Use four candidates per arm, same settings and paired seeds where supported. Inspect blind before revealing selection. Record visible hits/assessable by trait per arm, selected outcome, and whether a better candidate existed. Keep no-reference and Rotate changes provisional unless checked with their own fixed inputs. Revert or narrow wording that harms an established control or fails to improve the intended trait. Report inconclusive results explicitly. No live/Test writes, scheduled jobs, permanent tests or deployment. Record results here and archive on completion.

## Completed implementation and validation

Packets 1, 2 and 4 implemented. Costume-specific guidance is an optional module in the existing visibility package. Callers select it explicitly, keeping unrelated guidance intact. Wizard section facts also identify garment ownership without adding angle controls. Packet 3 evaluated and completed with no compiler changes retained. Existing canvas, ease, no-reference and orientation instructions were sufficient. The proposed dressed-reference additions produced no gain in the dev cases, so they were reverted. Rotate additions were also reverted because a fixed Rotate comparison was outside the bounded render trial. No mode, input order, reference path or legacy helper changed.

Packet 5 completed. The final revision passed all 20 scenarios with npm run test:e2e (2.4 minutes). Disposable checks passed eight costume guidance roles, unchanged head module selection, 16 view/reference/layer instruction previews and changed Python syntax. git diff --check passed. No permanent tests added.

### Luna comparison

Four AI_Proxy calls completed using codex:gpt-6-luna with identical four-image attachments and concise fixed visible targets per outfit. Both criteria caught every Tunic candidate's wrong side and short hem, and both ranked the missing-right-fan Solstice candidate last. New wording changed the best candidate among imperfect Tunics and among acceptable Solstice alternatives. This is no demonstrated ranking-accuracy gain. Retained review wording makes visible trade-offs explicit, without new scores or gates. The replay isolates the added criteria against a short base instruction rather than reproducing historical full review requests. Results are in issue-274-luna-comparison.json.

### Render comparison

All 24 paired renders completed through the installed AI_Proxy. Four seeds (101-104) per arm, fixed input files and captured settings per case. Three eight-image sheets were shuffled before inspection and their maps revealed afterward. Inspection used reduced previews to assess large features. Precise underbust alignment and subtle fabric ease remain uncertain. No pattern continuity scoring. Render inventory and hashes are in issue-274-render-comparison.json. Images remain in the private dev session.

| Case | Original | Proposed | Decision |
|---|---|---|---|
| Tunic BACK, compiler reference wording | 4/4 right-side longest point below knee, underlying sleeves visible | 4/4 same visible traits | No demonstrated gain. Revert compiler addition. |
| Long Vest BACK, compiler reference wording | 0/4 closed rear coat | 0/4 closed rear coat | No available winner for closure. Revert addition. Template facts and reference conditioning need correction. |
| Crop FRONT, short versus micro-cropped camisole with identical physical target | 4/4 visible abdomen and above-knee skirt | 4/4 same visible traits | No clear vocabulary advantage. Precise underbust alignment unclear. Keep terms optional. |

Tunic and Vest used original saved prompts and their fixed FRONT inputs, rather than D prompts. Crop used the D prompt with only the camisole term varied, with fixed original inputs. These assess local wording effects, not a complete mode or vocabulary comparison. No new automatic selection was performed. Selected-outcome benefit is therefore unmeasured. Four candidates per arm cannot establish a general Qwen effect. Shared authoring guidance has transport and workflow validation, not a measured end-to-end image-quality gain.

Actual generated workflow and PNG dimensions were 832 x 1216 (about 1 MP), with 40 steps from the saved Draft profile. Requests declare draft and a 1,048,576-pixel target. Their sizing record says 832 x 1248, while the frozen profile snapshot actually resolves to 832 x 1216. This existing discrepancy was observed and left outside the costume wording change. These were Draft renders throughout.

The supported dev launcher initially failed because this worktree lacked .venv. Created it and installed existing declared requirements, then launched the isolated session successfully. My disposable render consumer label had no registered result handler, so the coordinator retained some successful outputs as HARVEST_FAILED. Recovered the retained PNGs after matching ownership and output hashes, then committed their normal harvest receipts. No rerenders required for that recovery. The collector was corrected for the remaining outputs. One additional canary render completed before the 24 comparisons and is excluded from scores.

No live/Test creative records, image selections, locks, queues or service configuration were changed. No Production/Test deployment or merge performed. The dev session and its evidence are retained at E:/Zet/Zet_Library_Dev/sessions/issue274tunic.
