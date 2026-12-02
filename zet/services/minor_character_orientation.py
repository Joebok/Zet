"""Shared orientation wording for current and retained Minor Character workflows."""


def alignment_prompt(view):
    preserve = ("Preserve the character's identity, facial features, costume, equipment, "
                "anatomical asymmetry, colors, and art style from the image.")
    if view == "FRONT":
        return ("Turn the character in the image to a straight-on front view. Head, torso, and hips face the camera; "
                "both shoulders are equally visible. " + preserve)
    side = "left" if "LEFT" in view else "right"
    if "3_4" in view:
        orientation = (f"Turn the character in the image to a front three-quarter view showing the character's anatomical {side} side. "
                       "Keep part of the far side of the face and front of the torso visible.")
    else:
        orientation = (f"Turn the character in the image to a strict profile showing the character's anatomical {side} side. "
                       "The near side of the face is visible; the far eye is hidden.")
    return (orientation + " Head, torso, and hips share the same rotation; gaze follows the face. " + preserve)
