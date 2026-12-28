import base64
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import requests
from dotenv import load_dotenv

from experiments.compare_experiment import (
    STORIES,
    ask_b0_direct_prompts,
    run_b1_story2control,
)

load_dotenv()

OUT_DIR = Path("data/exp_images")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def generate_cf_image(prompt: str, out_path: Path, max_retries: int = 4):
    token = os.getenv("CLOUDFLARE_API_TOKEN")
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")

    if not token or not account_id:
        raise RuntimeError("缺少 CLOUDFLARE_API_TOKEN 或 CLOUDFLARE_ACCOUNT_ID")

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}"
        "/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "steps": 4,
    }

    for attempt in range(1, max_retries + 1):
        resp = requests.post(url, headers=headers, json=payload, timeout=60)

        if resp.status_code == 429:
            wait = 10 * attempt
            print(f"429 限流，等待 {wait} 秒後重試 ({attempt}/{max_retries})...")
            time.sleep(wait)
            continue

        resp.raise_for_status()
        data = resp.json()

        if not data.get("success") or "result" not in data:
            raise RuntimeError(f"Cloudflare 返回異常：{data}")

        b64_img = data["result"].get("image")
        if not b64_img:
            raise RuntimeError(f"找不到圖片資料：{data}")

        out_path.write_bytes(base64.b64decode(b64_img))
        print(f"已生成：{out_path}")
        return

    raise RuntimeError("多次重試後仍被 Cloudflare 限流，請稍後再執行。")


def main():
    # 先只跑一個故事，避免一次 12 張圖觸發限流
    selected = ["singing"]

    for name in selected:
        story = STORIES[name]["story"]
        print(f"\n=== {name} ===")

        b0_prompts = ask_b0_direct_prompts(story)
        for shot in b0_prompts:
            sid = shot["shot_id"]
            prompt = shot["prompt"]
            out = OUT_DIR / f"b0_{name}_shot{sid}.png"
            generate_cf_image(prompt, out)
            time.sleep(3)

        ir, violations, b1_prompts = run_b1_story2control(story)
        for shot in b1_prompts:
            sid = shot["shot_id"]
            prompt = shot["prompt"]
            out = OUT_DIR / f"b1_{name}_shot{sid}.png"
            generate_cf_image(prompt, out)
            time.sleep(3)

        print(f"B1 連續性違規：{len(violations)}")

    print(f"\n完成，圖片在：{OUT_DIR}")


if __name__ == "__main__":
    main()