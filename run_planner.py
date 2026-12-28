from src.planner import text_to_ir
from src.continuity import check_continuity

story = "一個穿黑色外套的女子在雨夜撿到一把紅色雨傘，進入咖啡廳後把雨傘交給朋友。"
ir = text_to_ir(story)
print(f"生成了 {len(ir.shots)} 個鏡頭")

violations = check_continuity(ir)
if violations:
    print("連續性問題：")
    for v in violations:
        print(" -", v)
else:
    print("連續性檢查通過")