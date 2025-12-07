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
        self._apply_random_deals(model)

        # 3. 随机移动
        self._apply_random_moves(model)

        # 4. 生成图像与状态文件（写入临时目录）
        sample_uid = str(uuid.uuid4())[:8]
        temp_dir = self._ensure_temp_dir()

        img_path = os.path.join(temp_dir, f"board_{sample_uid}.png")
        state_path = os.path.join(temp_dir, f"board_{sample_uid}.json")

        # 导出棋盘图像
        # exporter = ImageExporter(model_instance=model, card_dir=self.card_dir, output_path=img_path)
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
    # prompt 生成
    # ------------------------------------------------------------
    def prompt_func(self, identity: Dict[str, Any]) -> str:
        """
        生成提示语，交给 LLM 作为输入。
        """

        question = identity["question"]

        prompt = f"""
你是一位蜘蛛纸牌（Spider Solitaire）专家，能够根据游戏图像与 JSON 状态理解棋盘结构并进行精准推理。

任务：请回答下列与当前棋盘状态相关的问题。

问题：{question}

请根据图像（image_path 指向 PNG 文件）与 JSON 状态（state_path 指向游戏状态）进行推理。

最终请输出以下 JSON 格式：

``json
{{
    "answer": <你的答案>,
    "analysis": <你的推理过程>
}}
``

下面请开始推理。
""".strip()

        return prompt

    # ------------------------------------------------------------
    # 工具函数
    # ------------------------------------------------------------
    def _apply_random_deals(self, model: Model):
        """执行 0～max_random_deals 次随机发牌。"""
        deals = random.randint(0, self.max_random_deals)
        for _ in range(deals):
            if model.canDeal():
                model.dealUp()
            else:
                break

    def _apply_random_moves(self, model: Model):
        """执行 0～max_random_moves 次随机合法移动。"""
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

    def _ensure_temp_dir(self):
        """Bootcamp 标准：统一写入 bootcamp/spider_solitaire/data/tmp"""
        current_dir = os.path.dirname(os.path.abspath(__file__))
        tmp_dir = os.path.join(current_dir, "data", "tmp")
        os.makedirs(tmp_dir, exist_ok=True)
        return tmp_dir