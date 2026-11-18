"""LLM 适配层：OpenAI 兼容协议（DeepSeek/通义/智谱/Moonshot/OpenAI…）+ Anthropic。"""
import json
import re

import httpx

TIMEOUT = httpx.Timeout(90.0, connect=15.0)


class LLMError(Exception):
    pass


async def chat(model: dict, system: str, user: str, *, max_tokens: int = 1500) -> str:
    """model: {provider, base_url, model, api_key}"""
    base = model["base_url"].rstrip("/")
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        try:
            if model["provider"] == "anthropic":
                r = await client.post(
                    f"{base}/v1/messages",
                    headers={"x-api-key": model["api_key"], "anthropic-version": "2023-06-01"},
                    json={"model": model["model"], "max_tokens": max_tokens, "system": system,
                          "messages": [{"role": "user", "content": user}]},
                )
                r.raise_for_status()
                return "".join(b.get("text", "") for b in r.json().get("content", []))
            r = await client.post(
                f"{base}/chat/completions",
                headers={"Authorization": f"Bearer {model['api_key']}"},
                json={"model": model["model"], "max_tokens": max_tokens, "temperature": 0.2,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            raise LLMError(f"模型接口返回 {e.response.status_code}: {e.response.text[:200]}") from e
        except httpx.HTTPError as e:
            raise LLMError(f"模型接口请求失败: {e}") from e


def parse_json(text: str) -> dict:
    """容错解析：去掉 ```json 围栏，取第一个 {...} 块。"""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise LLMError("模型未返回有效 JSON")
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        raise LLMError(f"模型 JSON 解析失败: {e}") from e
