# eval_planner.py
import json
from collections import Counter

from src.planner import text_to_ir
from src.continuity import check_continuity
from eval_stories import STORIES


def evaluate_once(story_name: str, story: str) -> dict:
    try:
        ir = text_to_ir(story)
        violations = check_continuity(ir)
        non_empty = sum(1 for s in ir.shots if s.state_before and s.state_after)
        shot_count = len(ir.shots)
        return {
            "story": story_name,
            "ok": True,
            "shots": shot_count,
            "shot_count_ok": 3 <= shot_count <= 5,
            "violations": len(violations),
            "violation_details": violations,
            "state_completeness": non_empty / shot_count if shot_count else 0,
            "ir_json": ir.model_dump_json(indent=2),  # 留著事後複查
        }
    except Exception as e:
        return {"story": story_name, "ok": False, "error": str(e)}


def run_all(n_runs: int = 3) -> dict:
    per_run = []
    for i in range(n_runs):
        print(f"\n=== 第 {i+1}/{n_runs} 輪 ===")
        results = []
        for name, story in STORIES.items():
            print(f"  評測 {name} ...", end=" ", flush=True)
            r = evaluate_once(name, story)
            if r["ok"]:
                print(f"鏡頭 {r['shots']}，問題 {r['violations']}，完整率 {r['state_completeness']:.0%}")
            else:
                print(f"失敗：{r['error'][:80]}")
            results.append(r)
        per_run.append(results)

    # 彙總
    all_results = [r for run in per_run for r in run]
    total = len(all_results)
    parse_ok = sum(1 for r in all_results if r["ok"]) / total
    ok_runs = [r for r in all_results if r["ok"]]
    shot_ok = sum(1 for r in ok_runs if r["shot_count_ok"]) / max(len(ok_runs), 1)
    cont_ok = sum(1 for r in ok_runs if r["violations"] == 0) / max(len(ok_runs), 1)
    state_ok = sum(r["state_completeness"] for r in ok_runs) / max(len(ok_runs), 1)

    # 錯誤分布
    err_counter = Counter()
    for r in all_results:
        if not r["ok"]:
            err_counter[type(r.get("error", "?")).__name__] += 1

    summary = {
        "n_stories": len(STORIES),
        "n_runs": n_runs,
        "json_parse_rate": round(parse_ok, 2),
        "shot_count_3to5_rate": round(shot_ok, 2),
        "continuity_pass_rate": round(cont_ok, 2),
        "state_completeness_avg": round(state_ok, 2),
        "error_types": dict(err_counter),
    }

    print("\n===== 彙總 =====")
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    # 落盤
    with open("data/eval_report.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "runs": per_run}, f, ensure_ascii=False, indent=2)
    print("\n完整報告已存 data/eval_report.json（含每次生成的 IR，可複查）")

    return summary


if __name__ == "__main__":
    run_all(n_runs=3)