"""Bedrock writer: falls back to the next model when one is not enabled for the account."""
import httpx

from app import config, llm


class _Client:
    def __init__(self, statuses):
        self.statuses, self.urls = statuses, []

    def post(self, url, headers=None, json=None):
        self.urls.append(url)
        code = self.statuses.pop(0)
        body = {"output": {"message": {"content": [{"text": "AU Salary Account has no minimum balance."}]}},
                "usage": {"totalTokens": 12}} if code == 200 else {"message": "nope"}
        return httpx.Response(code, json=body, request=httpx.Request("POST", url))


def _run(monkeypatch, statuses):
    c = _Client(statuses)
    monkeypatch.setattr(llm, "_http", lambda: c)
    monkeypatch.setattr(llm, "_bedrock_ok", 0)
    monkeypatch.setattr(config, "LLM_PROVIDER", "bedrock")
    monkeypatch.setattr(config, "LLM_API_KEY", "token")
    monkeypatch.setattr(config, "LLM_ENABLED", True)
    monkeypatch.setattr(config, "BEDROCK_MODELS", ["au.anthropic.model-a", "apac.amazon.model-b"])
    blocks, info = llm.compose("minimum balance?", "en", ["AU Salary Account: no minimum balance."], ["AU Salary Account"])
    return c, blocks, info


def test_bedrock_falls_back_when_model_not_enabled(monkeypatch):
    c, blocks, info = _run(monkeypatch, [403, 200])
    assert info["used"] and info["model"] == "apac.amazon.model-b"
    assert "model-a" in c.urls[0] and "model-b" in c.urls[1]
    assert blocks[0]["text"].startswith("AU Salary Account")


def test_bedrock_server_error_is_not_masked(monkeypatch):
    _, blocks, info = _run(monkeypatch, [500])
    assert blocks is None and info["reason"].startswith("call_failed")


def test_profile_prefix():
    assert config._bedrock_model("anthropic.claude-haiku-5-5") == "au.anthropic.claude-haiku-5-5"
    assert config._bedrock_model("apac.amazon.nova-lite-v1:0") == "apac.amazon.nova-lite-v1:0"
