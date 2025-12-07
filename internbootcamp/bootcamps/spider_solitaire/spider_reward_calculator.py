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
            # 支持两种结构：
            # 1. identity["ground_truth"]["answer"] - 传统结构
            # 2. identity["answer"] - 当前结构（根据您的输出）
            if "ground_truth" in identity:
                gt_answer = identity["ground_truth"]["answer"]
            else:
                gt_answer = identity["answer"]  # ✅ 修复：支持直接在identity根目录的结构
        except Exception as e:
            print(f"⚠️ 获取真实答案失败: {e}, identity: {identity}")
            # ground truth 缺失 → 记为错误
            return format_score

        model_answer = extracted_output.get("answer")

        # 严格字符串对比，去除两端空白
        model_answer_str = str(model_answer).strip()
        gt_answer_str = str(gt_answer).strip()

        print(f"DEBUG: 模型答案: '{model_answer_str}'")  # ✅ 调试：查看比较的内容
        print(f"DEBUG: 真实答案: '{gt_answer_str}'")

        if model_answer_str == gt_answer_str:
            answer_score = 0.9
            print(f"DEBUG: 答案匹配！得分为: {format_score + answer_score}")  # ✅ 调试：匹配结果
        else:
            answer_score = 0.0
            print(f"DEBUG: 答案不匹配！得分为: {format_score + answer_score}")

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