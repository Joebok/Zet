# Costume Poses product specification

**Status** Proposed for review

## Purpose

Create reusable costumed character references with different head and body orientations. A scene can use a single image that shows the outfit, the intended head turn, and whatever facial detail is visible from that angle. The first supported operation is a head turn on a finished Costume Dressing image. The source stance, framing, and costume establish the reference pose. Narrative supplies scene-specific action, expression, gaze, and interaction when using it.

## Workspace

- **Poses** opens from the Costume Dressing workspace for the current universe, character phase, and outfit. An outfit is a costume alone or the exact costume and outerwear combination. Grouping, image viewing, run feedback, and navigation follow the Fitting Room pattern.
- Show eight body-view groups in the familiar Costume Dressing display order. Each shows the current locked Costume Dressing image with head and body aligned, followed by four turned-head slots. The aligned image is the source preview and opens its Costume Dressing view.
- Each turned-head slot opens a Candidate Board for that exact body/head pair. The overview distinguishes a locked image, a selected candidate awaiting lock, active work, an empty slot, and a missing prerequisite. A slot can hold one locked pose. Its board can hold four candidates from a run.
- Show both view names on the cards and in the viewer, such as **Body Back / Head Left Profile**. Show the standard **Draft** or **Final** quality pill on each image card, following the shared Candidate Board conventions.

## Supported turns

Each step moves 45° around Zet's existing eight-view orientation sequence, wrapping around at Front. The four slots represent two or one steps in either direction from the aligned view. In the table, Left follows the sequence from Front toward Front Left 3/4, and Right follows the reverse sequence. These labels describe steps through the view sequence. The explicit head-view name and the image define what the camera sees.

| Body and aligned head | Left 2 steps | Left 1 step | Right 1 step | Right 2 steps |
| --- | --- | --- | --- | --- |
| Front | Left Profile | Front Left 3/4 | Front Right 3/4 | Right Profile |
| Front Left 3/4 | Back Left 3/4 | Left Profile | Front | Front Right 3/4 |
| Front Right 3/4 | Front Left 3/4 | Front | Right Profile | Back Right 3/4 |
| Left Profile | Back | Back Left 3/4 | Front Left 3/4 | Front |
| Right Profile | Front | Front Right 3/4 | Back Right 3/4 | Back |
| Back Left 3/4 | Back Right 3/4 | Back | Left Profile | Front Left 3/4 |
| Back Right 3/4 | Front Right 3/4 | Right Profile | Back | Back Left 3/4 |
| Back | Right Profile | Back Right 3/4 | Back Left 3/4 | Left Profile |

The first release covers these 32 body/head pairs per outfit. Head tilt, body reposing, gaze controls, and free-angle turns are outside this scope.

## Source images and render intent

Each pair uses two current, published locks from the same character and phase. The order is fixed.

1. **Costume canvas.** The finished Costume Dressing image for the exact outfit and body view. It supplies the body orientation, stance, proportions, framing, garment layers, and rendering style.
2. **Head reference.** The Head Image Edit image for the requested head view. It supplies facial identity, head angle, and visible head and hairstyle details. Any shoulder or torso in the reference is incidental to the head crop. Costume-specific headwear and accessories come from the outfit and its Pose instructions.

Edit the costumed figure in place. Turn the whole head and adapt the neck join, hair silhouette and drape, and local garment overlap as needed. Preserve the figure and outfit outside the edited region. Keep identity, asymmetry, and attachments consistent as they rotate. Let the target angle and occlusion determine which facial features are visible. For example, **Body Back / Head Left Profile** keeps the torso and garment back facing the camera while showing the left profile from the head reference.

Each source is eligible at either quality. A Final run can use a locked Draft costume image, a locked Draft head image, or both directly. A missing or unavailable costume lock blocks that body's four turns. A missing or unavailable head lock blocks just the pairs that require that head view. Show the missing prerequisite and a link to its source board. Other eligible pairs remain runnable. No substitute angle is chosen automatically. Capture the exact prompt, source images in order, and render quality for each candidate so they are available in review and on retry.

## Run, review, and lock

1. **Run Poses** opens a Fitting Room-style dialog. Select any combination of eligible head turns, grouped by body view. Choose **Draft** or **Final** as the output quality for that run, based on expected image quality and render time. A body-group action opens the same dialog scoped to that group. Show the number of selected pairs and candidate renders before submission. One pair is four renders, one full body group is 16, and a full outfit is 128.
2. For each selected pair, render four candidates in the chosen quality and run one Luna Review for that pair. Review against the captured costume canvas, head reference, and pose prompt. Check body and head orientation, identity, preserved costume and framing, and the naturalness of the neck, hair, and clothing transitions. Rank only finished candidates from that run. Automatically select the highest ranked candidate when the review succeeds. Show ranking and evidence so the operator can choose a different candidate.
3. Show progress and failures by pair. Stop applies to the current run. A retry of interrupted work uses the captured inputs and retains completed work. A failed review leaves finished candidates available for review again or manual selection. If fewer than four renders finish, identify the partial result and review the finished images if any are available.
4. Use the same **Lock** action for a selected Draft or Final candidate. The standard action protects and publishes the image in Inventory as a distinct costume pose, labeled with character, phase, outfit, body view, head view, and quality. It becomes available as one reference in the existing Narrative picker. Luna's automatic selection alone does not publish anything.
5. A locked pair requires explicit **Unlock** before rerun or replacement. Unlock retires that pose as a current locked choice under the existing publication rules. Narrative scenes already using the published image keep their reference. For an unlocked pair with a selection, show the affected image and require approval before a rerun can replace it. Keep the prior selection until a replacement is ready. Source or template changes leave completed candidates and published poses usable. Show an observed source difference as an advisory.

## Pose template and improvement

The **Pose template** is a dedicated prompt source. It holds guidance specific to this operation and is edited from Poses. The existing Character and Costume templates remain the canonical sources for their workflows. Pose improvement saves to the Pose template, with no promotion step into those masters.

The template supports three scopes:

| Scope | What belongs there |
| --- | --- |
| Shared character-type guidance | Defaults for how features behave during a turn, such as how long hair falls against the fixed shoulders and back, or how ears and horns rotate with the skull. Apply only rules relevant to the character. |
| Character or phase guidance | Pose-specific exceptions for that character, such as where a braid is anchored or how asymmetric hair covers an ear at a particular angle. |
| Outfit guidance | Rules for a specific costume or exact layered outfit, such as how a raised collar overlaps the jaw or how a headpiece turns while a shoulder-fastened veil stays anchored. |

The compiled prompt picks applicable rules for the character, outfit, and requested body/head pair. Outfit details and torso occlusion can be conditioned on body view. Facial visibility and head attachments can be conditioned on head view. Rules about the join or overlap can apply to a specific pair. The source roles and requested angles govern the edit, with specific Pose instructions refining how relevant features are handled. Show the compiled prompt and its ordered source previews on the board.

**Improve Pose Template** can start from the workspace with written direction or from an image with that candidate preselected as evidence. Image-backed review compares the result with the same captured sources and requested pose. Suggestions identify the affected template scope and view pairs, with before and after prompt previews. The operator chooses what to save. New runs use saved changes. Finished images retain their original generation record.

## Decisions and limitations to carry into planning

- **Scope of costume-related corrections.** Pose-specific guidance belongs in the Pose template. If review finds a problem already present in the source image or its master, identify the upstream source for the operator. Long-hair and outerwear rules also need a clear resolution when two applicable instructions disagree. The proposed precedence for overlapping pose guidance is exact outfit and pair, then character or phase, then shared guidance. The preview should make the applied rule visible.
- **Two-step turns and occlusion.** A 90° turn is the edge of the requested range. High collars, hoods, rigid headwear, and long hair can make a pair difficult or anatomically implausible for a particular outfit. The operator decides whether a result is fit to lock. The model's reliability on these cases is unverified.
- **Scene pose authority.** Narrative's standard appearance reference carries identity and clothing. Describe the desired body direction, head turn, and gaze in the scene moment when those details matter. A separate Narrative pose-binding feature is outside this spec.

## Existing workflow references

- [Fitting Room dashboard behavior](../Docs/COMPONENTS/DASHBOARD_UI.md#fitting-room)
- [Fitting Room runs and prompt improvement](../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225)
- [Shared Candidate Board image cards](../Docs/COMPONENTS/CANDIDATE_BOARD.md)
- [Zet orientation and display order](../zet/services/view_conditioning_service.py)
- [Finished-image source and publication policy](../Docs/DECISIONS/0045-finished-image-source-policy.md)
- [Narrative appearance-reference behavior](../zet/services/narrative_prompt_service.py#L354)
