import json
import re
# from verl.Bootcampv2.base_reward_calculator import BaseRewardCalculator
from internbootcamp.src.base_reward_calculator import BaseRewardCalculator

class SpiderSolitaireRewardCalculator(BaseRewardCalculator):

    """
    Reward = format_score + answer_score
    format_score: 0 or 0.1
    answer_score: 0 or 0.9
    """

    @classmethod
    def extract_output(cls, response: str) -> dict:
        """
        从模型输出中抽取 {"answer": "..."}。
        模型可能输出：
        - 干净 JSON
        - 前面有解释，最后有 JSON
        - 非法格式

        返回结果结构：
        {
            "format": True/False,
            "answer": <string or None>,
            "str": <原始 answer 字面量，为 debug 用>
        }
        """

        if not response or not isinstance(response, str):
            return {"format": False, "answer": None, "str": ""}

        text = response.strip()

        # 1. 正则提取 JSON object（最 robust 的方式）
        json_pattern = r"\{[\s\S]*\}"
        match = re.search(json_pattern, text)
        if match:
            json_text = match.group(0)
            try:
                data = json.loads(json_text)
                if isinstance(data, dict) and "answer" in data:
                    ans = data["answer"]
                    if isinstance(ans, (str, int, float)):
                        return {
                            "format": True,
                            "answer": str(ans).strip(),
                            "str": str(ans).strip()
                        }
            except Exception:
                # JSON 解析失败则继续 fallback
                pass

        # 2. 如果模型只输出 Answer: xxx
        if "answer" in text.lower():
            # 简单提取 answer: xxx
            pattern = r"answer\s*[:：]\s*(.+)"
            m = re.search(pattern, text, re.IGNORECASE)
            if m:
                ans = m.group(1).strip()
                # 删除可能的引号
                ans = ans.replace('"', "").replace("'", "").strip()
                return {
                    "format": True,
                    "answer": ans,
                    "str": ans
                }

        # 3. 完全无法解析
        return {"format": False, "answer": None, "str": ""}

    @classmethod
    def _calculate_score(cls, extracted_output: dict, identity: dict) -> float:
        """
        format_score: 0 or 0.1
        answer_score: 0 or 0.9
        """

        # ---------- FORMAT SCORE ----------
        if extracted_output.get("format", False) and extracted_output.get("answer") is not None:
            format_score = 0.1
        else:
            format_score = 0.0
            return format_score  # 不解析答案，直接 return

        # ---------- ANSWER SCORE ----------
        gt_answer = None
        try:
            gt_answer = identity["ground_truth"]["answer"]
        except Exception:
            # ground truth 缺失 → 记为错误
            return format_score
        model_answer = extracted_output.get("answer")

        # 严格字符串对比（建议：全部 strip）
        if str(model_answer).strip() == str(gt_answer).strip():
            answer_score = 0.9
        else:
            answer_score = 0.0

        return format_score + answer_score

    @classmethod
    def _verify_correction(cls, extracted_output: dict, identity: dict) -> float:
        """
        Bootcampv2 需要 _verify_correction
        """
        return cls._calculate_score(extracted_output, identity)


# 手动测试
if __name__ == "__main__":
    identity = {
        "ground_truth": {
            "answer": "3"
        }
    }
    response = """
    {
        "answer": "3",
        "analysis": "示例"
    }
    """
    extracted = SpiderSolitaireRewardCalculator.extract_output(response)
    print("Extracted:", extracted)
    print("Score:", SpiderSolitaireRewardCalculator._calculate_score(extracted, identity))