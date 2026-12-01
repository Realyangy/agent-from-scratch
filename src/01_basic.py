import argparse
from llm_client import LLMClient, MODELS_DICT

# 预设的提示词
DEFAULT_PROMPT = "What is an AI agent? Explain briefly."

def main() -> None:
    parser = argparse.ArgumentParser(description="调用模型完成对话")
    parser.add_argument("--model", choices=MODELS_DICT, default="Qwen3.5-27b-AWQ-4bit")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    args = parser.parse_args()

    client = LLMClient(args.model)
    try:
        response = client.chat([{"role": "user", "content": args.prompt}])
    finally:
        client.close()

    clean_response = response.choices[0].message.content.strip().replace("\n\n", "")
    print("AI:", clean_response)


if __name__ == "__main__":
    main()
