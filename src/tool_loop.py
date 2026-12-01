import json
from typing import Any
from collections.abc import Callable

from llm_client import LLMClient


# 把函数封装成工具，可以被LLM调用
def function_tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": required or [],
                "additionalProperties": False,
            },
        },
    }


# 模型调用工具的循环：每一轮循环中，模型选择工具，调用工具，观测结果
def run_tool_loop(
        client,
        messages,
        tools, # 工具列表
        handlers, # 工具名称到函数的映射
        enable_thinking,
        max_steps, # 最大迭代轮次
        max_tokens,
        propagate_tool_errors, # 控制工具处理出错时是否直接抛出异常，若False，则将错误信息作为工具调用结果返回给模型
        **request_kwargs
    ):
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1.")
    if not tools:
        raise ValueError("At least one tool is required.")

    for _ in range(max_steps):
        if max_tokens is not None:
            request_kwargs["max_tokens"] = max_tokens

        # 输入历史对话记录和可调用的工具，LLM会自行选择合适的工具
        response = client.chat(
            messages,
            enable_thinking=enable_thinking,
            tools=tools,
            tool_choice="auto",
            **request_kwargs,
        )
        if not response.choices:
            raise RuntimeError("LLM returned nothing.")

        # 提取模型选择的工具
        message = response.choices[0].message
        tool_calls = message.tool_calls or []

        # 将本轮模型选择工具的记录加入对话历史
        assistant = {
            "role": "assistant",
            "content": message.content or "",
        }
        if tool_calls:
            assistant["tool_calls"] = [call.model_dump(exclude_none=True) for call in tool_calls]
        messages.append(assistant)

        # 模型没有进行工具选择
        if not tool_calls:
            answer = message.content
            if not answer.strip():
                raise RuntimeError("LLM did not call any tools.")
            return answer

        # 逐个执行选择的工具，并将调用结果加入对话历史
        for tool_call in tool_calls:
            name = tool_call.function.name # 工具名称
            raw_args = tool_call.function.arguments or "{}" # 模型给出的工具参数

            args = {}
            try:
                # 解析工具参数
                parsed = json.loads(raw_args)
                if not isinstance(parsed, dict):
                    raise ValueError("Tool arguments must be a JSON object.")
                args = parsed

                # 判断工具是否在可用列表中
                if name not in handlers:
                    raise ValueError(f"Unknown tool: {name}")

                # 调用工具
                result = handlers[name](**args)
                content = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)

            except Exception as exc:
                if propagate_tool_errors:
                    raise
                content = json.dumps({"error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": content,
            })

    raise RuntimeError(f"Agent exceeded max_steps={max_steps} without a final answer.")
