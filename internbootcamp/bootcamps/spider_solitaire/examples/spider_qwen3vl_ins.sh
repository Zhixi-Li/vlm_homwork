python -m internbootcamp.utils.run_evaluation \
  --dataset-path internbootcamp/bootcamps/spider_solitaire/data/spider_vqa/spider_20251207054539_train.jsonl \
  --output-dir internbootcamp/bootcamps/spider_solitaire/outputs/ \
  --api-key "null" \
  --api-url "https://notebook-inspire.sii.edu.cn/ws-9dcc0e1f-80a4-4af2-bc2f-0e352e7b17e6/project-81e35096-d2d9-4f32-bed3-0fe1938bfc20/user-df9a9890-ef9c-4a70-827a-b33a298d47ba/vscode/20b07585-0080-4561-b92c-cd8db54b8f8d/f3cd4af0-e156-409b-b017-7a8a8da3ff10/proxy/8030/v1" \
  --api-model "/inspire/hdd/project/multimodal-machine-learning-and-generative-model/public/models/Qwen/Qwen3-VL-32B-Instruct" \
  --reward-calculator-class "internbootcamp.bootcamps.spider_solitaire.spider_reward_calculator.SpiderSolitaireRewardCalculator"