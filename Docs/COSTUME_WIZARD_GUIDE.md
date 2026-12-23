# Draft and test a costume

1. Select the universe, character, and phase, then open **Costumes > Costume Wizard**. Give the costume a name and enter a short **Costume summary**, such as “Fitted indigo travel coat over charcoal trousers, with brown ankle boots and a brass clasp.” Mention deliberate changes from the references.
2. Leave **Include equipment, jewelry, and props** checked when those items are part of the costume. Clear it to skip that interview and omit removable items such as earrings, a satchel, or a hand-held prop. Integral closures and trim still belong in the costume.
3. Add one to three references with **Choose image**, **Paste image**, or **Image Inventory**, then caption each with what it contributes, such as “coat cut and layering” or “boot and buckle detail.” Click **Create Costume Draft**.

## Choose the wizard model

The **Wizard vision model** picker sits above **Create Costume Draft**. Each new costume starts with the configured Costume Wizard default. Choose a vision-capable Codex or Ollama model through the shared picker.

The revision workspace has one picker above all interview sections. Applying a choice saves it immediately with this wizard draft and uses it for subsequent drafting, retries, refinements, and private test reviews. It survives reloads and resumption, including in another tab. The picker is disabled while work runs. Changing models preserves existing text, unsaved edits, proposed replacements, and test images. If the saved model is unavailable, choose a compatible replacement explicitly.

Older drafts display the current wizard default until their model is captured on the next explicit save or action. Acceptance retains the choice in wizard history. Image generation settings and prompt refinement in Costume-Dressing keep their existing governance.

## Review the interviews

| Section | Check the bullets for |
| --- | --- |
| Costume at a glance | One opening sentence with the silhouette, main layers, and dominant colors, then the signature design details. |
| Upper body and waist | Neckline, sleeves, layering, fit, waistline, closures, fabrics, and trim supported by the references or your direction. |
| Lower body and footwear | Shape, length, drape, legwear, and shoes or boots. Use a separate `Footwear:` bullet for the footwear and `Footwear Contact:` only for unusual ground contact. |
| Equipment, jewelry, and props | One item per bullet, with size, attachment and anatomical side where known. Start with a label such as `Jewelry:`, `Equipment:`, or `Containers:`. |

Keep each bullet short. Use “brooch on the wearer’s left lapel” for stable placement. Save profile visibility, overlap, and hidden construction for review of the relevant Dressing view.

Use **Save Draft** after manual edits. For a proposed revision, enter direction on the relevant section and click **Refine section**, then check **Accept suggested replacement** and save if it is right. If a section needs attention, retry it or supply the facts yourself. Use **Leave section empty** for an optional section with no usable evidence. To return later, choose the entry under **Resume a draft** and click **Resume**. Each entry shows its creation time and a short session ID suffix so drafts with the same name and status remain distinguishable.

Each proposed replacement also has **Apply and save section** beside it. This accepts and saves only that replacement so you can continue refining another section without scrolling to Save Draft. Save any manual bullet edits first. Other pending proposals and their acceptance selections remain available.

New private test reviews automatically place relevant instructions in each affected **Revision direction** box. A finding may target both the overview and a detailed section: Costume at a glance supplies the generated scene identity and anchors, while Lower body and footwear supplies the separate Footwear field. Review and edit these instructions before refining each section. Older reviews remain readable; run a new test to receive targeted instructions.

Manual and staged directions survive section refinement, proposal acceptance, and draft saves, including directions for sections you have not processed yet. They also survive reloads when you resume the draft in the same browser tab. Cleared directions stay cleared; refreshing the same review does not reinsert them. Closing the tab ends this recovery scope. Directions stay until you edit or clear them, or accept or abandon the costume session.

## Test FRONT and accept

1. Open **Preview Costume.md** and check the saved text. The view-specific sections start empty. When accessories are skipped, check that the general and identity sections describe garments only.
2. Lock and publish **Character Assembly FRONT** for the same character and phase before clicking **Test Render**. Both Draft and Final Assembly locks are valid. Wait for the private FRONT image to load.
3. Compare the private result with the costume references for silhouette, layering, materials, footwear, and enabled accessories. Compare it with Assembly for identity, body proportions, pose, and framing. If a general fact needs correction, revise its interview section, check the preview, and test the new revision.
4. Click **Accept Costume** to save the template. The confirmation points to **Assets > Costume-Dressing** for production candidates. Test renders are labeled with their draft revision and open in the shared zoom viewer. Use **Post Render Adjustments** on a rendered view for view-specific changes.

## Zet Tester checkpoints

Use the isolated Zet Test universe selected by the case. Map `costume_extra_info`, when supplied, to **Costume summary**. Verify the reference preview and fill its caption before submitting. Use the checked default unless the case requests accessory omission. Record the effective Costume Wizard model, toggle setting, section status and any exact failure, the saved preview, each completed private render and revision, and costume acceptance. Report visible successes and mismatches separately from workflow completion. Inspect the existing task before repeating a submission after a timeout.

## Concise Ollama interviews

Section interviews use the costume's saved vision model and ordered references. Captions identify what each image contributes; explicit summary and revision direction take precedence over incidental styling. Unseen attributes should be omitted. Equipment excludes garments and footwear; an empty equipment section is valid.

New Ollama section interviews and refinements request at most 2,048 output tokens, temperature zero and no thinking. Overview allows three facts; other sections allow twelve, with at most 240 characters per fact. These bounds apply to AI responses, leaving manual edits unchanged. Larger wizard synthesis and review calls retain their existing settings. A failed section remains available for explicit retry or manual editing. An output-limit error means the response was incomplete; increasing the shared model limit is not an established remedy for repeated excessive generation. A bounded Vess Sleepwear replay completed both Upper body calls in 34 and 55 tokens and both empty Equipment calls in 6 tokens each. This establishes representative model adherence, not universal output-budget adequacy.

## Author and fit outerwear

Choose **Outerwear** as the template type to make a reusable coat, jacket, scarf
or similar layer. The Outerwear interview describes only the added garments and
how they fit over an unspecified underlying outfit. It replaces the ordinary
upper/lower outfit interviews. Overview and optional equipment still apply.

Choose a base costume for the private test and publish its Dressing FRONT first.
The test freezes that image and both templates privately. You can test against
another base on the next test without pairing the accepted template to either
base. Acceptance saves the reusable outerwear template. Open Assets > Costume
Dressing, choose a base costume and optional outerwear, then use that combination's
board. The base costume and each combination have independent outputs.

To render a non-FRONT combination view, publish the matching base-only view first.
The with-reference and rotation modes also need a selected different view in the
combined board. Use **Open base costume board** to prepare missing prerequisites.
Separate template edit actions identify the base and Outerwear source.

## Costume fidelity guidance (issue 274)

Drafting identifies which garment owns each sleeve, opening and hem. Supported physical length and fit targets accompany familiar garment terms where useful. General garment facts remain angle-free, and source observations remain factual. Explicit direction resolves conflicting descriptions. Review still requires human judgment when the image misses a clear target.
