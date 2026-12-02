import argparse
from pathlib import Path

from memory_manager import MemoryManager
from llm_client import LLMClient, MODELS_DICT
from tool_loop import function_tool, run_tool_loop

# 定义记忆保存工具，从上到下依次是：工具名称，工具描述，工具参数定义，必填参数列表
MEMORY_TOOL = function_tool(
    "saveMemory",
    "Save a genuinely new user fact or preference, or update a changed value",
    {
        "type": {
            "type": "string", # type参数的类型是字符串
            "enum": ["fact", "preference"] # 值只能从fact和preference中选择
        },
        "key": {
            "type": "string",
            "description": "Short identifier, e.g. favorite_food"
        },
        "value": {
            "type": "string",
            "description": "Exact information to remember"
        }
    },
    ["type", "key", "value"],
)

SYSTEM_PROMPT = """You are a helpful assistant with long-term memory.
Compare new information with the stored memories.
Use saveMemory only for new or changed facts/preferences, never save duplicates.
Answer questions using the memories."""

def main() -> None:
    parser = argparse.ArgumentParser(description="Persistent memory agent")
    parser.add_argument("--model", choices=MODELS_DICT, default="DeepSeekV4.1-Flash")
    parser.add_argument("--memory-file", type=Path, default=Path("/home/liyuyang/lyy/agent-from-scratch/output") / "agent-memory.json")
    parser.add_argument("--max-steps", type=int, default=5)
    args = parser.parse_args()

    # 创建记忆管理器
    memory = MemoryManager(args.memory_file)

    # 构造两轮对话的用户消息，第二轮对话用于检测模型是否记住了第一轮对话中的信息
    user_messages = [
        "Hi! My name is Alex and I love pizza.",
        "What's my name?",
        "What's my favorite food?",
    ]

    messages = []
    client = LLMClient(args.model)

    # 循环处理用户消息
    for prompt in user_messages:
        # 根据之前的记忆生成当前系统提示词
        system = SYSTEM_PROMPT+ memory.summary()

        # 更新对话历史，第一次循环时会初始化系统提示词，后续就会更新系统提示词
        if not messages:
            messages.append({"role": "system", "content": system})
        else:
            messages[0] = {"role": "system", "content": system}
        messages.append({"role": "user", "content": prompt})
        print(f"User: {prompt}")

        answer = run_tool_loop(
            client,
            messages,
            [MEMORY_TOOL],
            {"saveMemory": memory.add_memory},
            max_steps=args.max_steps,
            max_tokens=None,
            propagate_tool_errors=False,
        )
        print(f"AI: {answer}\n")
        client.close()

    print(f"Memory file: {memory.path}")

if __name__ == "__main__":
    main()
