import json


# 把函数封装成工具，可以被LLM调用
def function_tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name, # 工具名称
            "description": description, # 工具描述
            "parameters": {
                "type": "object",
                "properties": properties, # 工具的参数定义
                "required": required, # 必填参数列表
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
        max_steps, # 最大迭代轮次
        max_tokens,
        propagate_tool_errors, # 控制工具处理出错时是否直接抛出异常，若False，则将错误信息作为工具调用结果返回给模型
        **request_kwargs
    ):
    for i in range(max_steps):
        print(f"=== Step {i+1} in Tool Loop ===")
        if max_tokens is not None:
            request_kwargs["max_tokens"] = max_tokens

        # 输入历史对话记录和可调用的工具，LLM会自行选择合适的工具
        response = client.chat(
            messages,
            tools=tools,
            tool_choice="auto",
            **request_kwargs,
        )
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
            return message.content

        # 逐个执行选择的工具，并将调用结果加入对话历史
        for tool_call in tool_calls:
            name = tool_call.function.name # 工具名称
            raw_args = tool_call.function.arguments # 模型给出的工具参数
            print(f"Calling {name} with arguments: {raw_args}")

            try:
                # 解析工具参数
                args = json.loads(raw_args)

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
