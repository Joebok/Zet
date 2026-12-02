# Zet scene storyboard format version 1

Save UTF-8 JSON. The root contains `format: "zet-scene-storyboard"`, `version: 1`, a nonempty `title`, optional `brief`, and an ordered `scenes` array. A file may contain up to 100 scenes and must be under 2 MB. Text values are limited to 20,000 characters.

Each scene requires a unique local `key` and nonempty `title`. Optional shared direction fields are `intent`, `setting`, `camera`, `perspective`, `lighting`, `style`, `canvas` (default `16:9`), `use_universe_style`, and `universe_style_variant`.

`elements` is an array of `{key, name, kind, appearance}`. Element keys must be unique within a scene. `kind` is `subject`, `prop`, or `environment`; it defaults to `subject`. Image bindings are not part of this format.

`backdrop` is an object with optional `narrative`, `staging`, `physical_context`, `framing`, `use_transparent_background`, `universe_style_variant`, and `visual_overrides`.

`groups` is an ordered array. Each group requires a unique `key`, a nonempty `title`, and a nonempty `members` list of unique element keys defined in the same scene. Optional authoring fields match the backdrop fields and may also include `aspect_ratio`.

`assembly` is an object with optional `narrative`, `staging`, `physical_context`, `framing`, `use_transparent_background`, `universe_style_variant`, and `visual_overrides`. Use written relative placement and reading order in its staging. Do not include positioned image layers.

Unknown properties, unsupported versions, missing members, invalid canvas ratios, invalid field types, and duplicate keys are errors. Local keys are input references only; Zet generates its own record IDs. Exact file bytes define import identity, so any edited file imports as a separate story.
