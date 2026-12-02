import argparse
from llm_client import LLMClient, MODELS_DICT
from tool_loop import function_tool, run_tool_loop

# 系统提示词
SYSTEM_PROMPT = """You are a mathematical assistant using Reasoning + Acting (ReAct).
For any arithmetic operation, call one calculator tool and use its returned result as the next observation.
Do not fabricate tool results.
Continue until every requested quantity is calculated, then answer concisely."""

# 用户的问题
DEFAULT_PROMPT = """A store sells 15 items on Monday at $8 each, 20 items on Tuesday at $8 each, and 10 items on Wednesday at $8 each.
What's the average number of items sold per day, and what's the total revenue?"""

# 计算器工具定义
NUMBER_PROPERTIES = {"a": {"type": "number"}, "b": {"type": "number"}}
TOOLS = [
    function_tool("add", "Add two numbers", NUMBER_PROPERTIES, ["a", "b"]),
    function_tool("multiply", "Multiply two numbers", NUMBER_PROPERTIES, ["a", "b"]),
    function_tool("subtract", "Subtract b from a", NUMBER_PROPERTIES, ["a", "b"]),
    function_tool("divide", "Divide a by b", NUMBER_PROPERTIES, ["a", "b"]),
]

# 工具函数
def add(a: float, b: float) -> float:
    return a + b

def multiply(a: float, b: float) -> float:
    return a * b

def subtract(a: float, b: float) -> float:
    return a - b

def divide(a: float, b: float) -> float:
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b

# 工具及其函数的映射关系
HANDLERS = {"add": add, "multiply": multiply, "subtract": subtract, "divide": divide}


def main() -> None:
    parser = argparse.ArgumentParser(description="ReAct with calculator tools")
    parser.add_argument("--model", choices=MODELS_DICT, default="DeepSeekV4.1-Flash")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--max-steps", type=int, default=12)
    args = parser.parse_args()

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": args.prompt},
    ]

    client = LLMClient(args.model)
    answer = run_tool_loop(
        client,
        messages,
        TOOLS,
        HANDLERS,
        max_steps=args.max_steps,
        max_tokens=None,
        propagate_tool_errors=False
    )
    client.close()
    print("Answer:\n", answer)


if __name__ == "__main__":
    main()
