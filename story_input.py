from src.planner import text_to_ir
from src.continuity import check_continuity


def main():
    print("請輸入劇情（輸入空行結束）：")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)

    story = "\n".join(lines).strip()
    if not story:
        print("沒有輸入劇情，退出。")
        return

    print("\n正在生成 IR...")
    ir = text_to_ir(story)
    print(f"生成了 {len(ir.shots)} 個鏡頭\n")

    violations = check_continuity(ir)
    if violations:
        print("連續性問題：")
        for v in violations:
            print(" -", v)
    else:
        print("連續性檢查通過")

    out_path = f"data/ir_generated_{ir.story_id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(ir.model_dump_json(indent=2))
    print(f"\nIR 已保存到 {out_path}")


if __name__ == "__main__":
    main()