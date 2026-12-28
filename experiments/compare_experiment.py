import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from src.planner import text_to_ir
from src.continuity import check_continuity
from src.prompt_builder import build_image_prompt

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)
MODEL = os.getenv("LLM_MODEL")

STYLE_KEY = "cinematic_realistic"
STYLE_MARK = "Cinematic still"

STORIES = {
    "umbrella": {
        "story": "一名穿黑色外套的女子在雨夜撿到一把紅色雨傘，進入咖啡廳後把雨傘交給朋友。",
        "keywords": {
            "costume": ["black coat"],
            "prop": ["red umbrella", "umbrella"],
        },
    },
    "suspense": {
        "story": "一名偵探在犯罪現場桌上發現一隻帶血的手套，檢查後把它裝進證物袋。",
        "keywords": {
            "costume": ["trench coat"],
            "prop": ["bloodied glove", "glove", "evidence bag"],
        },
    },
    "singing": {
        "story": "一位穿白色連身裙的小女孩在舞台上唱歌，演唱結束後向觀眾鞠躬。",
        "keywords": {
            "costume": ["dress", "skirt", "outfit"],
            "prop": ["microphone", "mic"],
        },
    },
}


def ask_b0_direct_prompts(story: str):
    """B0：不經 IR、不檢查連續性，直接讓 LLM 寫 3 個圖像 Prompt。"""
    prompt = f"""你是一個短劇分鏡助手。
請把以下劇情拆成 3 個鏡頭，並為每個鏡頭直接寫一段英文生圖 prompt。

只輸出 JSON，格式如下：
{{"shots": [{{"shot_id": 1, "prompt": "..."}}, {{"shot_id": 2, "prompt": "..."}}, {{"shot_id": 3, "prompt": "..."}}]}}

劇情：
{story}
"""
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    raw = resp.choices[0].message.content
    data = json.loads(raw)
    return data.get("shots", [])


def run_b1_story2control(story: str):
    """B1：完整 Story2Control 流程。"""
    ir = text_to_ir(story)
    violations = check_continuity(ir)

    prompts = []
    for i, shot in enumerate(ir.shots):
        p = build_image_prompt(ir, i, STYLE_KEY)
        prompts.append({"shot_id": shot.shot_id, "prompt": p})

    return ir, violations, prompts


def contains_any(text: str, words):
    t = text.lower()
    return any(w.lower() in t for w in words)


def evaluate_prompts(prompts, keywords, require_style=True, require_camera=True):
    n = len(prompts)
    if n == 0:
        return {
            "shot_count_ok": False,
            "style_hit": False,
            "camera_hit": False,
            "costume_hit": False,
            "prop_hit": False,
        }

    joined = " ".join(p["prompt"].lower() for p in prompts)

    style_hit = (STYLE_MARK.lower() in joined) if require_style else True

    camera_terms = ["looking away", "no eye contact", "candid", "side profile"]
    camera_hit = any(term in joined for term in camera_terms) if require_camera else True

    costume_hit = contains_any(joined, keywords.get("costume", []))
    prop_hit = contains_any(joined, keywords.get("prop", []))

    return {
        "shot_count_ok": 3 <= n <= 5,
        "style_hit": style_hit,
        "camera_hit": camera_hit,
        "costume_hit": costume_hit,
        "prop_hit": prop_hit,
    }


def main():
    results = []

    for name, item in STORIES.items():
        story = item["story"]
        keywords = item["keywords"]

        print(f"\n=== Story: {name} ===")

        # B0
        try:
            b0_prompts = ask_b0_direct_prompts(story)
            b0_ok = True
        except Exception as e:
            b0_prompts = []
            b0_ok = False
            print("B0 error:", e)

        b0_eval = evaluate_prompts(
            b0_prompts, keywords, require_style=False, require_camera=False
        )

        # B1
        try:
            ir, violations, b1_prompts = run_b1_story2control(story)
            b1_ok = True
        except Exception as e:
            ir = None
            violations = []
            b1_prompts = []
            b1_ok = False
            print("B1 error:", e)

        b1_eval = evaluate_prompts(
            b1_prompts, keywords, require_style=True, require_camera=True
        )

        row = {
            "story": name,
            "b0_ok": b0_ok,
            "b0_shots": len(b0_prompts),
            "b0_schema_valid": False,  # B0 沒有 DramaIR
            "b0_continuity_pass": False,
            "b0_shot_count_ok": b0_eval["shot_count_ok"],
            "b0_style_hit": b0_eval["style_hit"],
            "b0_camera_hit": b0_eval["camera_hit"],
            "b0_costume_hit": b0_eval["costume_hit"],
            "b0_prop_hit": b0_eval["prop_hit"],
            "b1_ok": b1_ok,
            "b1_shots": len(b1_prompts),
            "b1_schema_valid": b1_ok,  # text_to_ir 成功即通過 Pydantic Schema
            "b1_continuity_violations": len(violations),
            "b1_continuity_pass": len(violations) == 0,
            "b1_shot_count_ok": b1_eval["shot_count_ok"],
            "b1_style_hit": b1_eval["style_hit"],
            "b1_camera_hit": b1_eval["camera_hit"],
            "b1_costume_hit": b1_eval["costume_hit"],
            "b1_prop_hit": b1_eval["prop_hit"],
            "b0_prompts": b0_prompts,
            "b1_prompts": b1_prompts,
        }
        results.append(row)

        print("B0 shots:", len(b0_prompts), b0_eval)
        print("B1 shots:", len(b1_prompts), "violations:", len(violations), b1_eval)

    # 匯總
    n = len(results)

    def rate(key):
        return round(sum(1 for r in results if r[key]) / n, 2)

    summary = {
        "n_stories": n,
        "b0_schema_valid_rate": 0.0,
        "b0_continuity_pass_rate": 0.0,
        "b0_shot_count_ok_rate": rate("b0_shot_count_ok"),
        "b0_costume_hit_rate": rate("b0_costume_hit"),
        "b0_prop_hit_rate": rate("b0_prop_hit"),
        "b1_schema_valid_rate": rate("b1_schema_valid"),
        "b1_continuity_pass_rate": rate("b1_continuity_pass"),
        "b1_shot_count_ok_rate": rate("b1_shot_count_ok"),
        "b1_style_hit_rate": rate("b1_style_hit"),
        "b1_camera_hit_rate": rate("b1_camera_hit"),
        "b1_costume_hit_rate": rate("b1_costume_hit"),
        "b1_prop_hit_rate": rate("b1_prop_hit"),
    }

    output = {
        "summary": summary,
        "results": results,
    }

    out_dir = Path("data")
    out_dir.mkdir(exist_ok=True)

    json_path = out_dir / "comparison_report.json"
    md_path = out_dir / "comparison_report.md"

    json_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    md_lines = [
        "# Story2Control vs Direct Prompt 對照實驗\n",
        "## Summary\n",
        "| 指標 | B0 Direct Prompt | B1 Story2Control |",
        "|---|---:|---:|",
        f"| Schema 有效 | {summary['b0_schema_valid_rate']} | {summary['b1_schema_valid_rate']} |",
        f"| 連續性通過 | {summary['b0_continuity_pass_rate']} | {summary['b1_continuity_pass_rate']} |",
        f"| 鏡頭數 3-5 | {summary['b0_shot_count_ok_rate']} | {summary['b1_shot_count_ok_rate']} |",
        f"| 畫風模板命中 | - | {summary['b1_style_hit_rate']} |",
        f"| 不看鏡頭控制命中 | - | {summary['b1_camera_hit_rate']} |",
        f"| 服裝關鍵詞命中 | {summary['b0_costume_hit_rate']} | {summary['b1_costume_hit_rate']} |",
        f"| 道具關鍵詞命中 | {summary['b0_prop_hit_rate']} | {summary['b1_prop_hit_rate']} |",
        "",
        "## 逐故事明細\n",
    ]

    for r in results:
        md_lines.append(f"### {r['story']}")
        md_lines.append(f"- B0 shots: {r['b0_shots']}, costume: {r['b0_costume_hit']}, prop: {r['b0_prop_hit']}")
        md_lines.append(f"- B1 shots: {r['b1_shots']}, violations: {r['b1_continuity_violations']}, style: {r['b1_style_hit']}, camera: {r['b1_camera_hit']}")
        md_lines.append("")

    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    print("\n===== Summary =====")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"\n報告已輸出：{json_path}")
    print(f"Markdown 已輸出：{md_path}")


if __name__ == "__main__":
    main()