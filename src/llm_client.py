import os
from openai import AsyncOpenAI, OpenAI

# 可用的模型名称
MODELS_DICT = {
    "Qwen3.5-27b-AWQ-4bit": {
        "model_path": "/home/flyvideo/Sata2/Models/LLM/Qwen3.5-27B-AWQ-4bit",
        "base_url": "http://localhost:8001/v1",
        "api_key": "EMPTY",
    },
    "DeepSeekV4.1-Flash": {
        "model_path": "deepseek-flash",
        "base_url": "https://api.deepseek.com/v1",
        "api_key": os.getenv("LYY_DEEPSEEK_API_KEY"),
    },
}

class LLMClient:
    def __init__(self, model_name):
        self.model_name = model_name
        self.client = None
        self.async_client = None
        self.timeout = 100
        self.max_retries = 2

        if model_name in MODELS_DICT:
            self.model = MODELS_DICT[model_name]["model_path"]
            self.base_url = MODELS_DICT[model_name]["base_url"]
            self.api_key = MODELS_DICT[model_name]["api_key"]
        else:
            raise ValueError(f"Unknown model: {model_name}. Choose model from {list(MODELS_DICT.keys())}.")


    # 配置调用LLM的参数
    def request_options(self, messages, enable_thinking, kwargs):
        extra_body = dict(kwargs.pop("extra_body", None) or {})

        # 关闭模型的思考模式
        if "qwen" in self.model_name.lower():
            thinking = dict(extra_body.get("chat_template_kwargs") or {})
            thinking["enable_thinking"] = enable_thinking
            extra_body["chat_template_kwargs"] = thinking
        elif "deepseek" in self.model_name.lower():
            thinking = dict(extra_body.get("thinking") or {})
            thinking["type"] = "enabled" if enable_thinking else "disabled"
            extra_body["thinking"] = thinking

        return {
            "model": self.model,
            "messages": messages,
            "extra_body": extra_body,
            **kwargs
        }


    # 同步调用 LLM
    def chat(self, messages, enable_thinking=False, **kwargs):
        options = self.request_options(messages, enable_thinking, kwargs)

        if self.client is None:
            self.client = OpenAI(
                base_url=self.base_url,
                api_key=self.api_key,
                timeout=self.timeout,
                max_retries=self.max_retries,
            )

        return self.client.chat.completions.create(**options)


    # 异步调用 LLM
    async def async_chat(self, messages, enable_thinking=False, **kwargs):
        options = self.request_options(messages, enable_thinking, kwargs)

        if self.async_client is None:
            self.async_client = AsyncOpenAI(
                base_url=self.base_url,
                api_key=self.api_key,
                timeout=self.timeout,
                max_retries=self.max_retries,
            )

        return await self.async_client.chat.completions.create(**options)


    # 统计一次调用LLM的计算开销
    @staticmethod
    def print_usage(usage):
        if usage is None:
            print("No token usage info received.")
            return
        print(f"Input: {usage.prompt_tokens}\nOutput:{usage.completion_tokens}\nTotal: {usage.total_tokens}")


    def close(self):
        """关闭同步客户端。"""
        if self.client is not None:
            self.client.close()
            self.client = None

    async def aclose(self):
        """关闭异步客户端。"""
        if self.async_client is not None:
            await self.async_client.close()
            self.async_client = None
