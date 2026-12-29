# Create a character and run its first Body and Head jobs

The Character Wizard uses reference images to draft Body and Head and hair observations for a new character phase. Publishing the wizard saves `Character.md`, which supplies the text for the two render jobs. Those jobs run separately. A wizard reference does not automatically become a render reference.

## Create the character

1. Choose **New > Character** from any dashboard page. Zet opens **Character Overview** and then the Character Wizard. Confirm the universe in the dashboard header. For testing, use [Zet Test](http://localhost:8082/?page=onboarding) with `ZetTester` selected.
2. For a clean run, leave **Resume draft** on **Start a new interview**. Enter the **Character Name** and **Character Phase**, then choose **Species** and **Gender Presentation**. Use a name that is free in this universe. Choose **Androgynous** when that is the intended presentation. Choose **Undecided** to describe the visible traits without assigning a gender. You can still create the character and render images with **Undecided**.
3. Choose a **Vision model**, such as Luna (`codex:gpt-6-luna`). Add one to three **Reference images** using **Choose image**, **Paste image**, or **Image Inventory**. Inventory selections are copied into this interview as reference uploads. You can use captions to describe what each image should contribute and **Direction** for any additional instructions. Click **Start interview**.
4. Wait for **Body** and **Head and hair** to show **Ready**. Both sections use the starting choices. The wizard also prepares Head-Image Edit starter sections. To accept the generated work as-is, leave the observations and starter sections unchanged.
5. Click **Preview Character.md** and check for validation errors. Click **Create character**. Wait for **Character created.** on **Character Overview**, then verify the new character and phase in the header.

To revise the intended species or presentation, change **Species** or **Gender Presentation** in draft review and click **Save draft edits**. Then enter a direction and click **Refine section** in each description you want to update. Use **Apply replacement** to keep the new text, then preview again. Saving metadata alone leaves the existing descriptions in place.

If a section shows **Needs attention**, read its notice. For ordinary authoring you can resume the draft and use **Retry section**. For an as-is acceptance test, record the first error and stop that attempt. Manual edits or using another model would skip the path under test.

To remove an unfinished interview from **Resume draft**, select it and click **Abandon draft**. Older interviews that use retired Head Image Construct sections are labeled **Retired template** and can be cleared the same way. Abandoning retains private interview records and any Character.md already published, including after an interrupted save. Closing with unsaved review edits saves those edits first; closing unsubmitted intake edits asks before discarding them.

## Create a character manually

Choose **Manual setup** from the Character Wizard intake when you want to author Character.md yourself. Enter the character name, phase, species and gender presentation, then edit the shared Character.md starter or load a UTF-8 Markdown file. The form values replace the corresponding template metadata when saved. Review the full template and choose **Create character** to validate and publish it. Leaving the dialog before creation discards its in-memory draft. Invalid or duplicate entries stay in the form so you can correct them. The new character opens in Character Overview after publication.

## Run Body Reference FRONT

1. Confirm the new character and phase are still selected. Choose **Assets > Body-Reference**.
2. On the FRONT tile, click **Open FRONT Candidate Board**. Use **Preview Prompt** to check that Zet can compile the prompt from the saved character and its governing templates. FRONT starts without a Body anchor.
3. Click **Draft 1** once to request one candidate. Keep the board open while it runs. Wait until the candidate is complete and its image loads. A queued request or an empty slot does not count as completion.

## Run Head Image Edit FRONT with no reference

1. Choose **Assets > Head Image Edit** for the same character and phase, then **Open FRONT Candidate Board**.
2. In **Container settings**, leave **Phase Change** off. Do not use **Upload FRONT** or save a locked source from another phase. If this board has a saved source and you intend to remove it, use **Clear source** and wait for the change to save. Turning off **Phase Change** alone does not clear a saved source.
3. Click **Preview Prompt** and confirm the reference list is empty. This is a separate check from whether the wizard used an image. Click **Draft 1** once and wait for a completed candidate with a loadable image.

## Confirm the result

For a functional run, finish when the wizard has created the character and both FRONT boards have a completed image with no error. Leave ranking, selection and locking for a separate review. If a job fails or stops progressing, record the exact message and the character, phase, pipeline, view and slot. Include the job or candidate ID if available in the board or **AI Queue**, and the release revision shown in the dashboard. Check the existing job before clicking **Draft 1** again.
## Cropped Head references for long hair

Set `HEAD_EDIT_LONG_HAIR_CROP` to `yes` for hair that continues past the shoulders. The Wizard can suggest this choice with its Head and hair observations. In review, edit or clear the field before publishing. Empty and missing settings leave the crop off. Enter the final endpoint and hem shape in Assembly Requirements so they apply when assembling the Head with its matching Body.
