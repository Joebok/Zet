# Costume Template

Costume Type: `[costume]`
Costume Name: `[Costume Name]`
Character Name: `[Character Name]`
Character Phase: `[Phase]`
Costume Role: `[Primary outfit / alternate outfit / disguise / formalwear / etc.]`
Footwear: `[boots / bare feet / sandals / shoes / etc.]`
Footwear Contact: `[How the footwear or feet should contact the ground in a neutral stance.]`

---


## Editing this template

Keep section boundary comments and role subheadings unchanged. Inside a grouped
section, General contains stable facts, View notes contains visibility or overlap
details, and Avoid contains prohibitions. Each role has independent view defaults.
Write one visual fact or instruction per bullet. Untagged bullets use that role's
default; a leading tag such as [f], [rearish], or [all] limits or restores views.
Use head/body domains for the intended orientation, and anatomical-left/right for
side-dependent facts. Preserve spatial annotations, image references, and costume
render-mode annotations. Leave unsupported details empty. Camera, alignment, pose,
and reference-binding rules come from shared configuration and compiler services.
For Outerwear, put the garments and layer fit in Outerwear and added items and
their design image tags in Equipment, Jewelry, and Props.
See the full Character Template Instructions and Costume Template Instructions in
Shared_Library/Characters/_Shared for tag groups, domains, spatial syntax and modes.


# Costume Description

<!-- ZET:BEGIN COSTUME_DESCRIPTION -->

### General

* Overall silhouette: `[stable silhouette supported by the references]`.
* Upper garment: `[supported cut, color, material, neckline, sleeves, and construction]`.
* Midsection and waist: `[supported waist construction, layering, and closures]`.
* Lower garment: `[supported garment type, length, drape, opening, and hem behavior]`.
* Legwear: `[supported legwear and color, or leave empty when unknown]`.
* Footwear: `[supported footwear design and visibility, or leave empty when unknown]`.
* Materials and colors: `[supported materials and dominant/accent colors]`.
* Fit: `[supported fit; clothing follows the character's existing anatomy]`.
* Forbidden drift: `[only likely, costume-specific unwanted changes supported by the design]`.

### View notes

<!-- ZET:VIEW_DOMAIN body -->

* `[Add only supported view-specific visibility, overlap, or silhouette facts. Start each fact with the narrowest applicable tag, such as [f] or [rearish]. Leave this section empty when no view-specific facts are needed.]`

### Avoid

<!-- ZET:VIEW_DOMAIN body -->

* `[Add only likely view-drift prohibitions, each with a view tag. Leave empty when none are needed.]`

<!-- ZET:END COSTUME_DESCRIPTION -->

---

# Equipment, Jewelry, and Props

<!-- ZET:BEGIN EQUIPMENT_JEWELRY_PROPS -->

### General

* `[Inventory supported worn or carried items with attachment points, anatomical sides, scale, materials, and colors where known. Leave this section empty if there are no supported items.]`

### View notes

<!-- ZET:VIEW_DOMAIN body -->

* `[Add only supported view-specific item visibility or occlusion, using a narrow view tag. Leave empty when no view-specific facts are needed.]`

<!-- ZET:END EQUIPMENT_JEWELRY_PROPS -->

---

# Costume Identity

## Costume Identity Rules

<!-- ZET:BEGIN COSTUME_IDENTITY_RULES -->

Costume preservation rules:

* Preserve `[primary costume silhouette]`.
* Preserve `[critical colors and materials]`.
* Preserve `[critical garment layers]`.
* Preserve `[critical jewelry/equipment]`.
* Preserve anatomical left/right placement.
* Do not simplify away key costume identity elements.

<!-- ZET:END COSTUME_IDENTITY_RULES -->

## Scene Costume Identity

<!-- ZET:BEGIN SCENE_COSTUME_IDENTITY -->



<!-- ZET:END SCENE_COSTUME_IDENTITY -->

## Scene Costume Anchors

<!-- ZET:BEGIN SCENE_COSTUME_ANCHORS -->



<!-- ZET:END SCENE_COSTUME_ANCHORS -->

# Outerwear

<!-- ZET:BEGIN COSTUME_OUTERWEAR -->

<!-- ZET:END COSTUME_OUTERWEAR -->

## Outerwear Fitment

<!-- ZET:BEGIN COSTUME_OUTERWEAR_FITMENT -->

<!-- ZET:END COSTUME_OUTERWEAR_FITMENT -->
