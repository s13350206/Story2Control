import sys
from pathlib import Path

from src.schema import DramaIR
from src.continuity import check_continuity


def main(arg: str) -> None:
    p = Path(arg)
    if p.suffix == ".json" and p.exists():
        ir = DramaIR.model_validate_json(p.read_text(encoding="utf-8"))
        source = str(p)
    else:
        from src.planner import text_to_ir
        story = p.read_text(encoding="utf-8") if p.exists() else arg
        ir = text_to_ir(story)
        source = "LLM planner"

    print(f"來源：{source}，共 {len(ir.shots)} 個鏡頭")
    violations = check_continuity(ir)
    if violations:
        print("連續性問題：")
        for v in violations:
            print(" -", v)
    else:
        print("連續性檢查通過")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "data/ir_umbrella_bad.json"
    main(target)