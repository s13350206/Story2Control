from src.schema import DramaIR

STYLE_PRESETS = {
    "guoman_2d": (
        "High-quality 2D donghua anime frame, clean line art, cel shading, "
        "cinematic lighting, detailed background, expressive characters, "
        "masterpiece, no text, no speech bubbles, no comic panels"
    ),
    "guoman_3d": (
        "Chinese 3D donghua style, stylized 3D animation, Unreal Engine 5 render, "
        "soft cinematic lighting, refined character design, detailed background"
    ),
    "short_drama_live": (
        "Chinese modern short drama still, cinematic candid shot, "
        "vertical framing, urban lighting, natural acting, film grain"
    ),
    "cinematic_realistic": (
        "Cinematic still, photorealistic, dramatic lighting, 35mm film, "
        "highly detailed, natural skin texture, shallow depth of field"
    ),
}


def _collect_characters(ir: DramaIR, shot):
    action_lower = shot.action.lower()
    state_keys = " ".join(shot.state_before.keys()).lower()

    matched = []
    for char_id, char in ir.characters.items():
        cid = char_id.lower()
        if cid in action_lower or cid in state_keys:
            matched.append(f"{char.appearance}, wearing {char.costume}")

    if not matched:
        matched = [
            f"{char.appearance}, wearing {char.costume}"
            for char in ir.characters.values()
        ]
    return matched


def build_image_prompt(
    ir: DramaIR, shot_index: int, style_key: str = "guoman_2d"
) -> str:
    shot = ir.shots[shot_index]
    style = STYLE_PRESETS.get(style_key, STYLE_PRESETS["guoman_2d"])

    props = [p.description for p in ir.props.values()]
    if props:
        prop_str = (
            f" KEY PROP: exactly one {', '.join(props)}, "
            "closed and clearly visible, no duplicate props."
        )
    else:
        prop_str = ""

    base = (
        f"Wide cinematic storyboard shot. "
        f"Location: {shot.location}. "
        f"Physical action: {shot.action}. "
        f"{prop_str}"
    )

    chars = _collect_characters(ir, shot)
    char_str = f" Characters: {'; '.join(chars)}." if chars else ""

    camera = (
        " Candid storyboard frame, side profile or three-quarter view, "
        "characters interacting with each other, looking at each other or at the prop, "
        "facing away from the viewer, natural dynamic pose, consistent character design."
    )

    return f"{base}{char_str} Style: {style}.{camera}"


def get_negative_prompt(style_key: str = "guoman_2d") -> str:
    base = (
        "front-facing portrait, eye contact with viewer, posing for photo, "
        "speech bubble, dialogue box, text, watermark, "
        "inconsistent face, different costume, duplicate props, deformed, bad anatomy"
    )
    if style_key == "guoman_3d":
        return base + ", flat 2d drawing, sketch, line art only"
    if style_key == "guoman_2d":
        return base + ", photorealistic, 3d render photo"
    return base