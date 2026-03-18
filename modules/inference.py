"""LLM inference via Claude API — single-pass vision analysis."""

import json
import os
import re

import anthropic

_client = None


def _get_client() -> anthropic.Anthropic:
    """Lazy-init the Anthropic client."""
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY not set. Set it as an environment variable:\n"
                '  $env:ANTHROPIC_API_KEY="sk-ant-..."'
            )
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def analyze(image_b64: str, model: str, system_prompt: str, options: dict,
            progress_cb=None) -> str:
    """Send screenshot to Claude and get poker advice."""
    if progress_cb:
        progress_cb("Analyzing with Claude...")

    client = _get_client()
    print(f"  [inference] Sending to {model}...")

    response = client.messages.create(
        model=model,
        max_tokens=options.get("num_predict", 300),
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": image_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": "Analyze this poker table screenshot and give your advice as JSON.",
                    },
                ],
            }
        ],
    )

    raw = response.content[0].text
    print(f"  [inference] Response:\n{raw}")
    return raw


def parse_advice(raw: str) -> dict:
    """Extract a JSON advice dict from model output, with raw-text fallback."""
    match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
    if match:
        try:
            data = json.loads(match.group())
            for key in ("action", "reasoning"):
                if key not in data:
                    data[key] = "N/A"
            return data
        except json.JSONDecodeError:
            pass
    return {
        "action": "CHECK",
        "reasoning": raw.strip()[:200],
        "hand": "?",
        "board": "?",
    }
