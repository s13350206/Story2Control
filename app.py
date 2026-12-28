import os
import base64
import requests
import streamlit as st
from dotenv import load_dotenv

from src.planner import text_to_ir
from src.continuity import check_continuity
from src.prompt_builder import build_image_prompt

try:
    from src.character_bible import build_character_bible
except ImportError:
    build_character_bible = None

load_dotenv()

st.set_page_config(page_title="Story2Control 分鏡生成器", layout="wide")
st.title("🎬 Story2Control 智能短劇分鏡生成器")
st.caption("Powered by Groq (文本規劃) + Cloudflare Workers AI / FLUX (圖像生成)")

# 初始化 Session State
if "ir_data" not in st.session_state:
    st.session_state.ir_data = None
if "generated_images" not in st.session_state:
    st.session_state.generated_images = {}
if "run_id" not in st.session_state:
    st.session_state.run_id = 0

# 左側輸入區
with st.sidebar:
    st.header("輸入劇情")
    story_input = st.text_area(
        "請輸入一段故事：",
        "一名穿黑色外套的女子在雨夜撿到一把紅色雨傘，進入咖啡廳後把雨傘交給朋友。",
        height=200,
    )
    btn_generate = st.button("生成分鏡 (IR)", type="primary")
    style_choice = st.selectbox(
        "畫風",
        ["guoman_2d", "guoman_3d", "short_drama_live"],
        index=0
    )
# 點擊生成：重新規劃並清空舊快取
if btn_generate and story_input.strip():
    with st.spinner("Groq 正在極速規劃分鏡..."):
        try:
            ir = text_to_ir(story_input.strip())

            st.session_state.ir_data = ir
            st.session_state.run_id += 1
            st.session_state.generated_images = {}

            # 清除舊的 Prompt 文本框快取
            for key in list(st.session_state.keys()):
                if key.startswith("prompt_"):
                    del st.session_state[key]

            st.success("✅ 分鏡生成完成！")

        except Exception as e:
            st.error(f"生成失敗: {e}")

# 主區域
if st.session_state.ir_data is not None:
    ir = st.session_state.ir_data
    run_id = st.session_state.run_id

    # 連續性檢查
    violations = check_continuity(ir)
    if violations:
        st.error(
            f"⚠️ 發現 {len(violations)} 個連續性問題：\n"
            + "\n".join(violations)
        )
    else:
        st.success("✅ 連續性檢查通過！")

    # 顯示角色設定卡
    if build_character_bible is not None:
        bible = build_character_bible(ir)
        with st.expander("🔒 角色設定卡 (Character Bible)", expanded=False):
            st.json(bible)

    st.subheader(f"共生成 {len(ir.shots)} 個鏡頭")

    for i, shot in enumerate(ir.shots):
        with st.expander(f"鏡頭 {shot.shot_id}: {shot.action}", expanded=True):
            col1, col2 = st.columns([1, 1])

            with col1:
                st.markdown("**JSON 狀態 (State)**")
                st.json(
                    {
                        "before": shot.state_before,
                        "after": shot.state_after,
                    }
                )

            with col2:
                st.markdown("**圖像提示詞 (可手動修改)**")

                default_prompt = build_image_prompt(ir, i, style_choice)

                editable_prompt = st.text_area(
                    "Prompt:",
                    value=default_prompt,
                    height=180,
                    key=f"prompt_{run_id}_{shot.shot_id}",
                )

                if st.button(
                    f"🎨 渲染鏡頭 {shot.shot_id} 畫面",
                    key=f"btn_{run_id}_{shot.shot_id}",
                ):
                    with st.spinner("Cloudflare FLUX 正在作畫，請稍候..."):
                        try:
                            CF_API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN", "")
                            CF_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")

                            if not CF_API_TOKEN or not CF_ACCOUNT_ID:
                                st.error(
                                    "缺少 CLOUDFLARE_API_TOKEN 或 "
                                    "CLOUDFLARE_ACCOUNT_ID，請檢查 .env"
                                )
                                st.stop()

                            invoke_url = (
                                "https://api.cloudflare.com/client/v4/accounts/"
                                f"{CF_ACCOUNT_ID}/ai/run/"
                                "@cf/black-forest-labs/flux-1-schnell"
                            )

                            headers = {
                                "Authorization": f"Bearer {CF_API_TOKEN}",
                                "Content-Type": "application/json",
                            }

                            payload = {
                                "prompt": editable_prompt,
                                "steps": 4,
                            }

                            response = requests.post(
                                invoke_url,
                                headers=headers,
                                json=payload,
                                timeout=60,
                            )

                            if not response.ok:
                                st.error(
                                    f"API 返回 {response.status_code} 錯誤："
                                    f"{response.text}"
                                )
                                st.stop()

                            result = response.json()

                            if (
                                result.get("success")
                                and "result" in result
                                and "image" in result["result"]
                            ):
                                image_bytes = base64.b64decode(
                                    result["result"]["image"]
                                )
                                st.session_state.generated_images[
                                    shot.shot_id
                                ] = image_bytes
                            else:
                                st.error(f"生成失敗，API 返回：{result}")

                        except requests.exceptions.Timeout:
                            st.error(
                                "⏰ 請求超時（60秒），請稍後再點一次。"
                            )
                        except Exception as e:
                            st.error(f"畫圖失敗: {e}")

            # 圖片統一顯示在兩欄下方
            if shot.shot_id in st.session_state.generated_images:
                st.image(
                    st.session_state.generated_images[shot.shot_id],
                    caption=f"鏡頭 {shot.shot_id} 畫面",
                    width="stretch",
                )