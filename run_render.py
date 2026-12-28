from src.schema import DramaIR
from src.prompt_builder import export_prompts

# 读取你之前生成的成功 IR
ir = DramaIR.model_validate_json(open("data/ir_umbrella_good.json", "r", encoding="utf-8").read())

# 导出提示词
export_prompts(ir, "data/image_prompts.txt")
print("提示词已导出到 data/image_prompts.txt，快去复制到 Midjourney/即梦 试试看！")