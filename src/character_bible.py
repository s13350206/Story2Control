from src.schema import DramaIR


def _clean(text: str | None) -> str:
    return " ".join((text or "").strip().split())


def build_character_bible(ir: DramaIR) -> dict[str, dict[str, str]]:
    """
    從 DramaIR.characters 建立固定角色設定卡。
    這份設定卡之後會被 prompt_builder 強制注入到每個鏡頭。
    """
    bible: dict[str, dict[str, str]] = {}

    for char_id, char in ir.characters.items():
        appearance = _clean(char.appearance)
        costume = _clean(char.costume)

        # 如果 LLM 給得太短，補上鎖定詞，避免 "young girl" 這種太抽象的描述
        if len(appearance.split()) < 4:
            appearance = (
                f"{appearance}, consistent facial features, "
                "exact same face across all shots"
            )

        if len(costume.split()) < 2:
            costume = f"{costume}, exact same outfit across all shots"

        lock_text = f"{appearance}, wearing {costume}"

        bible[char_id] = {
            "appearance": appearance,
            "costume": costume,
            "lock": lock_text,
        }

    return bible