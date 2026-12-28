import json
import os

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import ValidationError

from src.schema import DramaIR

load_dotenv()

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
)
MODEL = os.getenv("LLM_MODEL")


def _build_prompt(user_story: str) -> str:
    schema_json = json.dumps(
        DramaIR.model_json_schema(), ensure_ascii=False, indent=2
    )
    return f"""你是一個短劇分鏡規劃器。將用戶的高階劇情展開為符合以下 JSON Schema 的 DramaIR。

Schema：
{schema_json}

硬性規則（違反任何一條都算錯誤）：
1. 每個鏡頭的 state_before 必須繼承上一個鏡頭 state_after 中所有 key 的值，不能憑空出現或消失。
2. 如果某個狀態（如服裝、道具歸屬）要改變，必須有一個鏡頭在 state_after 中體現這個改變，且下一個鏡頭的 state_before 與之相同。
3. 道具的 holder 可以是角色 ID，也可以是 "scene" / "shop" 等場景標識。
4. 每個 shot 的 visual_checks 至少包含一條 identity 檢查（針對該鏡頭出現的角色）。
5. 只輸出 JSON，不要 markdown 代碼塊，不要解釋。
6. 【鏡頭數量與粒度】對於極簡劇情，請強制按照「全景交代環境、中景展示動作、特寫展示道具/表情」的規律，拆分出至少 3 個鏡頭；對於複雜劇情，請合併同類動作，最多不超過 5 個鏡頭。
7. 【角色外貌必須具體】characters 的 appearance 不能只寫 "young girl" 或 "man"，必須包含年齡、髮型、髮色、五官特徵，例如 "a 28-year-old woman with shoulder-length black hair, sharp dark eyes, fair skin"。這些特徵必須貫穿整個故事，不能改變。
8. 【action 必須是可畫出的物理動作】不要只寫 notices / realizes / thinks / feels。必須寫出明確身體動作，例如：
   - woman bends down and picks up the red umbrella from the wet ground
   - woman hands the umbrella to her friend inside the coffee shop
   - little girl bows to the audience on stage
   避免抽象、內心戲、鏡頭外發生的事。

用戶劇情：
{user_story}
"""


def text_to_ir(user_story: str, max_retries: int = 2) -> DramaIR:
    messages = [{"role": "user", "content": _build_prompt(user_story)}]

    for attempt in range(max_retries + 1):
        resp = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        raw = resp.choices[0].message.content

        try:
            return DramaIR.model_validate_json(raw)
        except ValidationError as e:
            if attempt == max_retries:
                raise
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"上一次輸出未通過 schema 校驗，錯誤如下：\n{e}\n"
                        "請只輸出修正後的完整 JSON。"
                    ),
                }
            )