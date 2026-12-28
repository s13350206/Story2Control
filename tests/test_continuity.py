import json

import pytest
from pydantic import ValidationError

from src.schema import DramaIR
from src.continuity import check_continuity


def load(path: str) -> DramaIR:
    with open(path, encoding="utf-8") as f:
        return DramaIR.model_validate(json.load(f))


def test_bad_ir_detected():
    ir = load("data/ir_umbrella_bad.json")
    violations = check_continuity(ir)
    assert len(violations) >= 1
    assert any("Shot 2" in v for v in violations)
    assert any("umbrella_owner" in v for v in violations)


def test_good_ir_passes():
    ir = load("data/ir_umbrella_good.json")
    assert check_continuity(ir) == []


def test_missing_required_field_raises():
    with open("data/ir_umbrella_good.json", encoding="utf-8") as f:
        raw = json.load(f)
    del raw["story_id"]  # 刪掉必填字段
    with pytest.raises(ValidationError):
        DramaIR.model_validate(raw)


def test_conflicting_state_detected():
    """直接構造一份狀態冲突的 IR，不依賴文件。"""
    raw = {
        "story_id": "T",
        "characters": {"A": {"character_id": "A", "appearance": "x", "costume": "y"}},
        "props": {"p": {"prop_id": "p", "description": "d", "holder": "A"}},
        "shots": [
            {"shot_id": 1, "location": "L1", "action": "a1",
             "state_before": {}, "state_after": {"owner": "A"}},
            {"shot_id": 2, "location": "L2", "action": "a2",
             "state_before": {"owner": "B"}, "state_after": {}},
        ],
    }
    ir = DramaIR.model_validate(raw)
    violations = check_continuity(ir)
    assert len(violations) == 1
    assert "不連續" in violations[0]


def test_suspense_ir_passes():
    ir = load("data/ir_suspense.json")
    assert check_continuity(ir) == []


def test_romance_costume_change_detected():
    ir = load("data/ir_romance.json")
    violations = check_continuity(ir)
    assert any("M_costume" in v for v in violations)
    assert any("Shot 2" in v for v in violations)


def test_all_ir_parse():
    """三份 IR 都必須能被 schema 解析，包括帶 visual_checks 的。"""
    for p in ["data/ir_umbrella_good.json", "data/ir_suspense.json", "data/ir_romance.json"]:
        load(p)  # 不拋異常即通過