import os
from huggingface_hub import InferenceClient
from src.schema import DramaIR
from src.prompt_builder import build_image_prompt
from dotenv import load_dotenv

load_dotenv()

# 把 HF_TOKEN 写在你的 .env 里
client = InferenceClient(token=os.getenv("HF_TOKEN"))

ir = DramaIR.model_validate_json(open("data/ir_umbrella_good.json", "r", encoding="utf-8").read())

# 用 Groq 生成的提示词，去白嫖 HF 的 SDXL 画图模型
prompt = build_image_prompt(ir, 0)
print(f"正在生成图片: {prompt}")

image = client.text_to_image(prompt, model="stabilityai/stable-diffusion-xl-base-1.0")
image.save("data/shot1_output.png")
print("图片已保存到 data/shot1_output.png！")