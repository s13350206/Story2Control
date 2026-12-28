from pydantic import BaseModel, Field


class VisualCheck(BaseModel):
    check_type: str            # "identity" / "prop_holder" / "background"
    target: str                # "A" / "umbrella"
    expected: str              # "same_as_shot_1" / "A" / "continuous"
    verify_by: str             # "arcface" / "vlm_question" / "vbench"
    question: str | None = None  # 僅 vlm_question 用


class CharacterState(BaseModel):
    character_id: str
    appearance: str
    costume: str


class PropState(BaseModel):
    prop_id: str
    description: str
    holder: str | None = None


class Shot(BaseModel):
    shot_id: int
    location: str
    action: str
    state_before: dict[str, str] = Field(default_factory=dict)
    state_after: dict[str, str] = Field(default_factory=dict)
    visual_checks: list[VisualCheck] = Field(default_factory=list)


class DramaIR(BaseModel):
    story_id: str
    characters: dict[str, CharacterState]
    props: dict[str, PropState]
    shots: list[Shot]