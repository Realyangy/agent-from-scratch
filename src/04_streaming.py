"""
LLM的流式输出，也就是逐个token的输出
"""

import argparse
from llm_client import LLMClient, MODELS_DICT


def main() -> None:
    parser = argparse.ArgumentParser(description="Streaming Output")
    parser.add_argument("--model", choices=MODELS_DICT, default="Qwen3.5-27b-AWQ-4bit")
    parser.add_argument("--max-tokens", type=int, default=1000)
    args = parser.parse_args()
    if args.max_tokens < 1:
        parser.error("--max-tokens must > 0")

    client = LLMClient(args.model)
    print(f"Current model：{client.model_name}；max_tokens={args.max_tokens}")
    print("Streaming:\n", end="", flush=True)

    prompt = "How are you?"
    messages=[{"role": "user", "content": prompt}]

    stream = client.chat(messages, max_tokens=args.max_tokens, stream=True)
    for event in stream:
        if not event.choices:
            continue
        
        # 读取LLM流式输出的增量内容
        text = event.choices[0].delta.content or ""
        # 不自动换行，且立刻刷新输出输出缓冲区
        print(text, end="", flush=True)
    client.close()


if __name__ == "__main__":
    main()
