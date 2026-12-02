import argparse
from datetime import datetime

from llm_client import LLMClient, MODELS_DICT
from tool_loop import function_tool, run_tool_loop


SYSTEM_PROMPT = """You are a professional chronologist.
When the user asks for the current time, use the getCurrentTime tool.
Convert the tool's 12-hour clock into 24-hour HH:MM format without seconds.
Never invent the current time."""

# 可选的工具列表，当前只有一个用于获取时间的工具
TOOLS = [function_tool("getCurrentTime", "Get the current local time as a 12-hour clock string", {}, [])]

# 获取当前时间的工具函数
def get_current_time():
    return datetime.now().strftime("%I:%M:%S %p")

# 工具到函数的映射，便于在工具调用循环中找到对应的处理函数
HEADERS = {"getCurrentTime": get_current_time}

def main() -> None:
    parser = argparse.ArgumentParser(description="tool-calling agent")
    parser.add_argument("--model", choices=MODELS_DICT, default="DeepSeekV4.1-Flash")
    parser.add_argument("--prompt", default="What time is it right now?")
    parser.add_argument("--max-steps", type=int, default=5)
    args = parser.parse_args()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": args.prompt},
    ]

    client = LLMClient(args.model)
    answer = run_tool_loop(
        client, messages, TOOLS, HEADERS,
        max_steps=args.max_steps,
        max_tokens=None,
        propagate_tool_errors=False,
    )
    client.close()
    print("AI:", answer)


if __name__ == "__main__":
    main()
