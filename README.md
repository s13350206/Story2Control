# Story2Control

一個基於 DramaIR 與連續性檢查的 AI 短劇分鏡原型工具。

## 功能

- 輸入劇情，由 Groq LLM 產生結構化 DramaIR JSON
- 使用 Pydantic 驗證 Schema
- 使用 Continuity Manager 檢查角色、服裝與道具狀態連續性
- 將 IR 編譯成圖像提示詞，支援可切換畫風模板
- 使用 Cloudflare Workers AI + FLUX.1-schnell 生成分鏡圖
- Streamlit 網頁介面顯示 JSON、提示詞與圖片

## 安裝

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt