---
name: scene-storyboard
description: Turn a visual storyboard into a structured Zet story file with ordered scenes, backdrops, interaction groups, and complete staging inputs.
---

# Create a Zet scene storyboard

Use this skill when the user wants a visual story prepared for import into Zet Narrative Scenes. Ask about missing creative choices instead of inventing specific story facts. The result is a JSON file the user selects in Zet.

Zet's in-app wizard may request one bounded scene-sequence proposal, one selected scene, or a focused backdrop, interaction-group, or assembly refinement. Treat accepted constraints as governing input. Return material questions separately from proposals. Never assume earlier conversation or unselected sources are available; identify assumptions and missing references explicitly. The user reviews and accepts every proposal before it becomes draft state.

## Authoring rules

- Create one ordered scene per distinct shot or visual beat. This format is visual only: do not include music timing, lyrics, cues, or animation shots.
- Give every scene a backdrop and an assembly instruction. Add one group for each independently renderable interaction. Keep people or objects together when they touch, exchange something, or need a coordinated pose.
- Define visible subjects, props, and environments once in the scene's `elements`, then use their local keys in backdrop or group membership. Do not make library asset IDs up.
- Keep appearance stable in element `appearance`. Put action, emotion, expression, pose, gaze, contact, arrangement, and crop in the group's authoring fields.
- Describe the setting, camera, perspective, lighting, art style, and canvas in the scene. Preserve continuity constraints in the relevant intent, appearance, action, or staging text.
- Write final assembly staging as relative placement, scale, depth, overlap, and visual reading order. Do not give numerical canvas coordinates or assume that images exist.
- Include full inputs where known: `narrative`, `staging`, `physical_context`, and `framing`. Use optional transparency and visual overrides only when intentional.
- References are optional. Zet will ask the user to choose Inventory references after import. Keep an element's name and appearance even when no reference is selected.
- Emit exactly the versioned structure in [the format reference](references/import-format.md). Validate the JSON structure and unique local keys before delivery. Never add unsupported properties.

## Delivery

Save the JSON as a `.json` file, then tell the user to open Zet, select the intended universe, choose **Narrative Scenes > Import storyboard**, select the file, review the scene breakdown, and confirm. Reimporting identical bytes reopens the existing story. Editing the file creates a separate story.
