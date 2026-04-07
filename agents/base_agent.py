"""
Base agent with LLM provider fallback chain.
Kiro (Anthropic-compatible) -> OpenAI -> Error
Handles extended thinking for Kiro, standard chat for OpenAI.
"""

import json
import time
import requests
from config import Config


class LLMProvider:
    """Manages LLM provider fallback chain."""

    @staticmethod
    def call(prompt, system_prompt="", max_tokens=4096, json_mode=False):
        """
        Call LLM with automatic fallback.
        Returns: {"content": str, "provider": str, "model": str, "usage": dict}
        """
        errors = []

        for provider in Config.LLM_PROVIDERS:
            try:
                if provider == "kiro" and Config.KIRO_API_KEY:
                    result = LLMProvider._call_kiro(prompt, system_prompt, max_tokens)
                    if result:
                        result["provider"] = "kiro"
                        return result
                elif provider == "groq" and Config.GROQ_API_KEY:
                    result = LLMProvider._call_openai_compat(
                        prompt, system_prompt, max_tokens, json_mode,
                        Config.GROQ_BASE_URL, Config.GROQ_API_KEY, Config.GROQ_MODEL,
                    )
                    if result:
                        result["provider"] = "groq"
                        return result
                elif provider == "openrouter" and Config.OPENROUTER_API_KEY:
                    result = LLMProvider._call_openai_compat(
                        prompt, system_prompt, max_tokens, json_mode,
                        Config.OPENROUTER_BASE_URL, Config.OPENROUTER_API_KEY, Config.OPENROUTER_MODEL,
                    )
                    if result:
                        result["provider"] = "openrouter"
                        return result
                elif provider == "openai" and Config.OPENAI_API_KEY:
                    result = LLMProvider._call_openai_compat(
                        prompt, system_prompt, max_tokens, json_mode,
                        Config.OPENAI_BASE_URL, Config.OPENAI_API_KEY, Config.OPENAI_MODEL,
                    )
                    if result:
                        result["provider"] = "openai"
                        return result
            except Exception as e:
                errors.append(f"{provider}: {str(e)}")
                continue

        raise Exception(f"All LLM providers failed: {'; '.join(errors)}")

    @staticmethod
    def _call_kiro(prompt, system_prompt="", max_tokens=4096):
        """Call Kiro (Anthropic-compatible) endpoint."""
        url = f"{Config.KIRO_BASE_URL}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": Config.KIRO_API_KEY,
            "anthropic-version": "2023-06-01",
        }

        messages = []
        if system_prompt:
            # Anthropic uses system as a top-level param
            pass
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": Config.KIRO_MODEL,
            "max_tokens": max_tokens,
            "messages": messages,
            "stream": False,
        }
        if system_prompt:
            payload["system"] = system_prompt

        resp = requests.post(url, headers=headers, json=payload, timeout=120)

        if resp.status_code != 200:
            raise Exception(f"Kiro API error {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        content = ""
        for block in data.get("content", []):
            if block.get("type") == "text":
                content += block.get("text", "")

        if not content:
            raise Exception("Kiro returned empty content")

        return {
            "content": content,
            "model": data.get("model", Config.KIRO_MODEL),
            "usage": data.get("usage", {}),
        }

    @staticmethod
    def _call_openai_compat(prompt, system_prompt="", max_tokens=4096, json_mode=False,
                            base_url=None, api_key=None, model=None):
        """Call any OpenAI-compatible endpoint (OpenAI, Groq, OpenRouter, etc.)."""
        url = f"{base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://localhost",
            "X-Title": "SEO Blog Creator",
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": messages,
            "temperature": 0.7,
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        resp = requests.post(url, headers=headers, json=payload, timeout=120)

        if resp.status_code != 200:
            raise Exception(f"{base_url} API error {resp.status_code}: {resp.text[:300]}")

        data = resp.json()
        content = data["choices"][0]["message"]["content"]

        return {
            "content": content,
            "model": data.get("model", model),
            "usage": data.get("usage", {}),
        }

    @staticmethod
    def call_json(prompt, system_prompt="", max_tokens=4096):
        """Call LLM and parse response as JSON."""
        result = LLMProvider.call(
            prompt=prompt + "\n\nRespond ONLY with valid JSON, no markdown or explanation.",
            system_prompt=system_prompt,
            max_tokens=max_tokens,
        )
        content = result["content"].strip()
        # Try to extract JSON from markdown code blocks if present
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        try:
            parsed = json.loads(content)
            result["parsed"] = parsed
            return result
        except json.JSONDecodeError:
            # Try to find JSON in the content
            start = content.find('{')
            end = content.rfind('}')
            if start != -1 and end != -1:
                try:
                    parsed = json.loads(content[start:end + 1])
                    result["parsed"] = parsed
                    return result
                except json.JSONDecodeError:
                    pass
            # Try array
            start = content.find('[')
            end = content.rfind(']')
            if start != -1 and end != -1:
                try:
                    parsed = json.loads(content[start:end + 1])
                    result["parsed"] = parsed
                    return result
                except json.JSONDecodeError:
                    pass

            result["parsed"] = {"raw": content}
            return result


class BaseAgent:
    """Base class for all specialized agents."""

    SYSTEM_PROMPT = "You are a helpful AI assistant specialized in SEO and content creation."

    @classmethod
    def generate(cls, prompt, max_tokens=4096):
        """Generate text content."""
        return LLMProvider.call(
            prompt=prompt,
            system_prompt=cls.SYSTEM_PROMPT,
            max_tokens=max_tokens,
        )

    @classmethod
    def generate_json(cls, prompt, max_tokens=4096):
        """Generate and parse JSON content."""
        return LLMProvider.call_json(
            prompt=prompt,
            system_prompt=cls.SYSTEM_PROMPT,
            max_tokens=max_tokens,
        )
