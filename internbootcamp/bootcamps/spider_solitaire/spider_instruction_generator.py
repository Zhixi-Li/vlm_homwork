import os
import uuid
import random
from typing import Dict, Any, Optional

from internbootcamp.src.base_instruction_generator import BaseInstructionGenerator

# 引入你迁移的 spider_solitaire_raw 代码
from internbootcamp.bootcamps.spider_solitaire.src.model import Model
from internbootcamp.bootcamps.spider_solitaire.src.image_exporter import ImageExporter
from internbootcamp.bootcamps.spider_solitaire.src.QA_generator import generate_spider_QA


class SpiderSolitaireInstructionGenerator(BaseInstructionGenerator):
    """
    Spider Solitaire 指令管理器，用于生成一条 VQA 训练数据。
    """

    def __init__(
        self,
        num_waste: int = 10,
        max_random_deals: int = 3,
        max_random_moves: int = 3,
        card_dir: str = None,
        seed: Optional[int] = None,
    ):
        """
        初始化 Spider Solitaire 数据生成器。

        Args:
            num_waste (int): 废牌堆数量（8 / 9 / 10）
            max_random_deals (int): 最多随机发牌次数
            max_random_moves (int): 最多随机移动次数
            card_dir (str): cards/ 目录路径（默认自动推断）
            seed (int): 随机种子
        """
        super().__init__()

        self.num_waste = num_waste
        self.max_random_deals = max_random_deals
        self.max_random_moves = max_random_moves

        self.seed = seed
        if seed is not None:
            random.seed(seed)

        # 自动推断 cards 目录
        if card_dir is None:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            card_dir = os.path.join(current_dir, "src", "cards")

        self.card_dir = card_dir

    # ------------------------------------------------------------
    # 核心函数：负责返回 identity（交给 data_generation 序列化）
    # ------------------------------------------------------------
    def case_generator(self) -> Dict[str, Any]:
        """
        生成一条 Spider VQA 数据样本。
        返回 identity（纯 dict），由 data_generation 写入 jsonl。
        """
        # 1. 初始化游戏
        model = Model(num_waste=self.num_waste)

        # 2. 随机 deal
        deals = random.randint(0, self.max_random_deals)
        for _ in range(deals):
            if model.canDeal():
                model.dealUp()
            else:
                break

        # 3. 随机移动
        moves = random.randint(0, self.max_random_moves)
        for _ in range(moves):
            possible_moves = model.get_all_possible_moves()
            if not possible_moves:
                break
            src_pile, dst_pile, card_idx = random.choice(possible_moves)

            model.grab(src_pile, card_idx)
            if dst_pile >= model.num_waste:
                model.selectionToFoundation(dst_pile - model.num_waste)
            else:
                model.selectionToWaste(dst_pile)

        # 4. 生成图像与状态文件（写入临时目录）
        sample_uid = str(uuid.uuid4())[:8]
        current_dir = os.path.dirname(os.path.abspath(__file__))
        temp_dir = os.path.join(current_dir, "data", "tmp")
        os.makedirs(temp_dir, exist_ok=True)

        img_path = os.path.join(temp_dir, f"board_{sample_uid}.png")
        state_path = os.path.join(temp_dir, f"board_{sample_uid}.json")

        # 导出棋盘图像
        exporter = ImageExporter(model, self.card_dir, img_path)
        exporter.generate_image()

        # 保存 state json
        model.save_to_json(file_path=temp_dir, file_name=f"board_{sample_uid}.json")

        # 5. 生成一个 QA（你可根据需要扩展成多问题）
        qa_type, qa_level, question, qid, qdesc, answer, analysis, options = \
            generate_spider_QA(model, num=0, num_waste=self.num_waste)

        # identity 结构（可被 data_generation 序列化）
        identity = {
            "image_path": img_path,
            "state_path": state_path,
            "qa_type": qa_type,
            "qa_level": qa_level,
            "question": question,
            "question_id": qid,
            "question_description": qdesc,
            "answer": answer,
            "analysis": analysis,
            "options": options,
            "num_waste": self.num_waste,
        }

        return identity

    # ------------------------------------------------------------
    # 优化后的 prompt 生成
    # ------------------------------------------------------------
    def prompt_func(self, identity: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成多模态输入（文本 + 图像）- 优化版本

        Args:
            identity: 包含问题、图像路径等信息的字典

        Returns:
            dict: {
                "prompt_txt": str,  # 文本提示
                "prompt_img": str,  # 图像路径
                "question": str     # 问题
            }
        """

        question = identity["question"]
        qa_type = identity.get("qa_type", "StateInfo")
        options = identity.get("options")

        # 根据问题类型调整提示
        if options:
            # 选择题
            answer_format_hint = "请从给定的选项中选择一个正确答案（如 'A', 'B', 'C' 等）"
            answer_example = '"A"'
        else:
            # 填空题
            answer_format_hint = "请给出简洁明确的答案（数字、卡牌名称或描述性文字）"
            answer_example = '"3"' if "how many" in question.lower() else '"Spade King"'

        # 优化后的prompt - 包含详细的指导和示例
        prompt_txt = f"""你是一位蜘蛛纸牌（Spider Solitaire）视觉分析专家。你的任务是仔细观察游戏棋盘图像，理解当前游戏状态，并根据提供的问题进行精准推理和回答。

# 重要提示
1. **仔细观察图像**：注意每个waste pile中卡牌的排列、花色、点数、朝向（face-up/face-down）
2. **注意编号规则**：
   - Waste pile从左到右编号为 0, 1, 2, ...
   - 每个pile中的卡牌从底部（最下面）开始编号为 0, 1, 2, ...
3. **分步推理**：先观察图像细节，再结合游戏规则，最后得出答案
4. **准确输出**：严格按照JSON格式输出，确保answer字段准确

# 问题
{question}

# 回答要求
- **answer**: {answer_format_hint}
- **analysis**: 详细说明你的推理过程，包括：
  1. 你观察到的关键信息（哪些pile、哪些卡牌）
  2. 应用的游戏规则或逻辑
  3. 如何得出最终答案

# 输出格式
请严格按照以下JSON格式输出（不要添加任何其他内容）：

```json
{{
    "answer": {answer_example},
    "analysis": "第一步，我观察到... 第二步，根据规则... 因此答案是..."
}}
```

# 示例（仅供参考格式）
如果问题是"How many times can the stockpile still deal cards?"，正确的输出应该是：

```json
{{
    "answer": "2",
    "analysis": "通过观察图像左上角的stockpile区域，我可以看到有2层重叠的卡牌。根据蜘蛛纸牌规则，每层卡牌代表可以发牌一次。因此，stockpile还可以发牌2次。"
}}
```

现在，请根据上述图像和问题，给出你的答案。记住：
1. 仔细观察图像中的每个细节
2. 按步骤进行推理
3. 严格遵循JSON输出格式
4. 确保answer字段的值准确无误

开始作答：""".strip()

        # 返回字典格式，包含图像路径
        return {
            "prompt_txt": prompt_txt,
            "prompt_img": identity["image_path"],
            "question": question
        }
