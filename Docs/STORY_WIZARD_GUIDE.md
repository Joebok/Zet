# Story wizard

The Story wizard starts an editable visual storyboard and exports the supported
version-1 file for the existing Narrative Scenes importer. The wizard keeps its
saved draft and selected study/continuity context in the selected universe.

Open **Narrative Scenes > Story wizard**, enter a title and brief, and create a
draft. Select established study fields as JSON when needed. An optional source
story supplies broad story discussion to sequence drafting. Map a wizard scene
key to a saved source scene ID to include that scene's scoped planning context.
Preview selected context before dispatch; the preview displays the actual
selected sources. An unmapped wizard scene has no resolved temporal continuity.

Propose a scene sequence, review its questions or proposed beats, and accept or
reject it. Develop one saved scene at a time, then review and resolve the result.
The JSON editor can edit every portable version-1 scene, element, backdrop,
interaction-group, and assembly field. Save to keep work and resume later. A stale revision requires reloading. Copy unsaved edits before reloading, then compare them with the latest draft. Proposal controls act on the attempt shown in your tab.

Complete scenes require intent, elements, backdrop direction, assembly staging,
and narrative/staging for each interaction group. Every visible subject and prop
must belong to a group. Validate and preview to see the importer breakdown and
reference gaps. Download a validated `.json` file, then choose **Import
storyboard** in Narrative Scenes and review the importer preview.

Portable storyboard version 1 contains visual authoring only. Selected study
fields, source mappings, questions, and proposal history stay in the saved wizard
session and are not embedded in the download. After a complete draft passes validation, choose **Save and validate publication review** after changing reference or continuity choices. Then choose **Create Narrative story** to publish the reviewed choices. Publication uses a session-specific destination and can be reopened from the wizard. Once publication starts, the draft is frozen. A partial publication can be resumed or kept for manual completion in Narrative. The element review searches approved Inventory images and lets you choose an exact image or available logical reference, plus an optional study link. An optional continuity JSON review can define participants, wizard-scene element bindings and facts; the server maps those keys to the created Narrative records. Review evidence captures selected image-byte checksums and study revision/content projections; changes to a chosen source before its binding is written require another review. Drafting context is not accepted automatically. Publication creates authoring records only and does not start image work. The portable file download and separate importer remain available.

AI requests use the configured `narrative_story_wizard` model role through
AI_Proxy. A sequence or scene request is bounded, saved before dispatch, and
reviewed before acceptance. Retry reuses its frozen request. Changes to a draft
make an outstanding proposal stale.

Publishing opens the normal Narrative story. From that saved story, **Revise
this story with a proposal** can add an ordered scene or revise a saved
interaction without copying the story. The separate revision session does not
change the wizard's accepted draft or publication receipt. Review each change
group and its affected work before Apply; saved image and render evidence stay
attached to their existing Narrative records. See [Narrative](COMPONENTS/NARRATIVE.md#scoped-revisions-of-existing-stories-issue-185).

## Worked example - The Last Ferry

Use a practice universe with Narrative assistance configured. Interviews, Ask
and proposals can use provider credits. You can stop after any saved step.
The example uses one character, one prop and two scenes. Model wording will vary.

1. In **Narrative Scenes > Narrative Studies > New study**, choose **character**
   and enter **Mara**. Put "Keeps the ferry running for isolated neighbors" in
   **motivations** and "Short sentences. Gives times instead of apologies." in
   **voice**. Leave the artwork links empty. Choose **Save study**.
2. Under **Develop this study**, select **voice**. Choose **Ask about this study**
   and ask "Give me one line Mara would say to a late passenger. Which detail
   informed it?" Check that the reply uses her speech pattern. Reopen Mara.
   The answer should have left her saved voice unchanged.
3. For an optional edit, select **voice**, choose a model and enter "Make her
   warmer without adding words." Choose **Start interview**, answer any questions
   and read the suggestions. Select only a change you like and choose **Apply
   selected suggestions**. Reopen Mara to check the result. You can also save
   a **prop** study called Brass bell with the rule "Rings only at departure."
4. Return to **Narrative Scenes > Story wizard**. Title it **The Last Ferry**.
   Enter "Two silent scenes at dusk. Mara waits beside a brass bell on a foggy
   pier. The fog lifts and she rings the bell. Show the decision through her
   hands. No other characters." Choose **Create draft**. Bookmark the draft URL.
5. Expand **Available studies**. Copy Mara's ID into the following JSON in
   **Study IDs and selected fields**, replacing MARA_ID inside the quotes.

   ```json
   [{"id":"MARA_ID","fields":["motivations","voice"]}]
   ```

   Leave source story blank and mappings at `{}`. Choose **Save draft**, then
   **Preview selected context**. Check that only the intended material appears.
   This preview saves the source selection. Save any storyboard edits first.
6. Use **Propose scene sequence**. If prompted, answer "Keep both scenes on the
   same pier." Review the beats. If the bell rings early, **Reject proposal**,
   clarify **Draft direction** and propose again. Otherwise **Accept proposal**.
   Reload the bookmark and check that both scenes are still there.
7. In **Develop scene**, pick the first scene. Enter "Her open hand stops short
   of the bell rope." Choose **Develop selected scene**, review and accept.
   Repeat for the second with "Her fist closes on the rope as the fog lifts."
   Check the saved **Storyboard draft** for the second scene's actual `key`.
8. **Validate and preview**. Fix any missing intent, backdrop, interaction or
   assembly direction. Include Mara and the bell in interaction groups wherever
   visible. Save edits and validate again. **Download storyboard** gives you a
   portable visual copy. Skip importing it if you are creating the story below.
9. Under **Review element references and studies**, link Mara's study to her
   draft elements. Choose approved Inventory references if available. In
   **Reviewed story continuity**, use the following, replacing SECOND_KEY with
   the second scene key. The weather change belongs to this story.

   ```json
   {
     "participants": [],
     "scenes": {},
     "facts": [{
       "key": "fog_lifts", "subjects": [], "status": "accepted",
       "text": "The fog has lifted.", "anchor": "SECOND_KEY",
       "audience": "all", "visible": true
     }]
   }
   ```

10. **Save and validate publication review**. Check the links and fact after
    reload. **Create Narrative story** commits those choices and freezes the
    wizard draft. Expect a normal two-scene story and no render. If interrupted,
    reopen the bookmark and **Resume publication** when offered.
11. Inspect **Story continuity** in the story. Confirm the fact points to the
    second saved scene. **Preview story context** gives the author a broad view.
    To check the reveal, ask in each scene's scoped context "Has the fog lifted
    yet? Use only established continuity." Check the supplied evidence for the
    fact in scene two only. Broad story discussion can include later events.
12. Choose **Revise this story with a proposal > One interaction**. Pick Mara's
    second interaction. Enter "Show the effort in her grip. Keep the weather and
    timing unchanged." **Prepare proposal**, compare before and proposed text,
    accept or reject each group and **Preview selected changes**. Only **Apply
    reviewed changes** if the scope is right. Reopen both scenes. The first
    should be unchanged and the second should contain the accepted edit.
13. After preparing a prompt through normal Narrative work, use **Explain
    prompt** on the candidate board. For an existing rendered candidate use
    **Explain image**. Ask "What evidence supports the hand position? What
    cannot be verified?" Compare with the captured prompt and available inputs.
    Missing evidence can limit the answer. Explanation should leave the image
    and selection intact.
