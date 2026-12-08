"""Unit-Tests für den NEAR-AI-Client (`src.interpreter._call_near_ai`) inkl. SSE-Streaming & Reasoning-Handling."""

from __future__ import annotations

import json
import logging
from typing import Any

import requests

from src.interpreter import (
    DEFAULT_NEAR_AI_MAX_TOKENS,
    DEFAULT_NEAR_AI_TIMEOUT,
    _call_near_ai,
)


class _FakeResponse:
    def __init__(
        self,
        *,
        status_code: int = 200,
        headers: dict[str, str] | None = None,
        json_data: dict[str, Any] | None = None,
        sse_lines: list[bytes] | None = None,
        text: str = "",
    ) -> None:
        self.status_code = status_code
        self.headers = headers or {}
        self._json_data = json_data
        self._sse_lines = sse_lines or []
        self.text = text

    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            err = requests.HTTPError(f"HTTP {self.status_code}")
            err.response = self  # type: ignore[assignment]
            raise err

    def json(self) -> dict[str, Any]:
        assert self._json_data is not None
        return self._json_data

    def iter_lines(self, decode_unicode: bool = False):
        for line in self._sse_lines:
            yield line.decode("utf-8") if decode_unicode else line


def _sse_event(payload: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(payload, ensure_ascii=False)}".encode("utf-8")


def _configure_env(monkeypatch, **extra: str) -> None:
    monkeypatch.setenv("NEAR_AI_API_KEY", "sk-test-valid-key-12345")
    monkeypatch.setenv("NEAR_AI_BASE_URL", "https://cloud-api.near.ai/v1")
    monkeypatch.setenv("NEAR_AI_MODEL", "anthropic/claude-haiku-5-5")
    for k in ("NEAR_AI_MAX_TOKENS", "NEAR_AI_TIMEOUT", "NEAR_AI_STREAM", "NEAR_AI_REASONING_EFFORT"):
        monkeypatch.delenv(k, raising=False)
    for k, v in extra.items():
        monkeypatch.setenv(k, v)


def test_sse_streaming_utf8_and_ignores_reasoning_content(monkeypatch) -> None:
    _configure_env(monkeypatch)
    captured: dict[str, Any] = {}

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        captured["stream"] = stream
        return _FakeResponse(
            headers={"Content-Type": "text/event-stream"},
            sse_lines=[
                _sse_event({
                    "model": "claude-haiku-5-5",
                    "choices": [{"delta": {"role": "assistant", "reasoning_content": "Internes Denken..."}, "finish_reason": None}],
                }),
                _sse_event({
                    "choices": [{"delta": {"content": "### 1. Überblick · Präzise Prüfung\n"}, "finish_reason": None}],
                }),
                _sse_event({
                    "choices": [{"delta": {"content": "Größere Polarität für Beratungsgespräche."}, "finish_reason": "stop"}],
                }),
                b"data: [DONE]",
            ],
        )

    monkeypatch.setattr(requests, "post", fake_post)
    res = _call_near_ai("System", "User", "Fallback", perspective="counselor", module="western")

    assert res["used_ai"] is True
    assert res["provider"] == "NEAR AI Cloud"
    assert res["model"] == "claude-haiku-5-5"
    assert res["notice"] is None
    assert res["finish_reason"] == "stop"
    assert res["truncated"] is False
    assert "### 1. Überblick · Präzise Prüfung" in res["summary_markdown"]
    assert "Größere Polarität" in res["summary_markdown"]
    assert "Internes Denken" not in res["summary_markdown"]
    assert captured["stream"] is True
    assert captured["json"]["stream"] is True
    assert captured["json"]["max_tokens"] == DEFAULT_NEAR_AI_MAX_TOKENS
    assert captured["timeout"] == (15, DEFAULT_NEAR_AI_TIMEOUT)


def test_json_response_with_reasoning_content_succeeds(monkeypatch) -> None:
    _configure_env(monkeypatch, NEAR_AI_STREAM="false")

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        assert stream is False
        assert "stream" not in json
        return _FakeResponse(
            headers={"Content-Type": "application/json"},
            json_data={
                "model": "claude-haiku-5-5",
                "usage": {"prompt_tokens": 3900, "completion_tokens": 1800},
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "reasoning_content": "Verborgene Kette...",
                            "content": "### 1. Handout\nWertschätzende Übersicht ohne Prognose.",
                        },
                    }
                ],
            },
        )

    monkeypatch.setattr(requests, "post", fake_post)
    res = _call_near_ai("System", "User", "Fallback", perspective="client_handout", module="western")

    assert res["used_ai"] is True
    assert res["notice"] is None
    assert res["usage"] == {"prompt_tokens": 3900, "completion_tokens": 1800}
    assert "Wertschätzende Übersicht" in res["summary_markdown"]
    assert "Verborgene Kette" not in res["summary_markdown"]


def test_length_finish_reason_preserves_substantial_content(monkeypatch, caplog) -> None:
    _configure_env(monkeypatch, NEAR_AI_STREAM="false")
    long_markdown = "### 1. System-Überblick\n" + ("Methodische Einordnung der Radixfaktoren. " * 12)

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        return _FakeResponse(
            headers={"Content-Type": "application/json"},
            json_data={
                "model": "claude-haiku-5-5",
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"role": "assistant", "content": long_markdown},
                    }
                ],
            },
        )

    monkeypatch.setattr(requests, "post", fake_post)
    with caplog.at_level(logging.WARNING):
        res = _call_near_ai("System", "User", "Statischer Fallback", perspective="counselor", module="western")

    assert res["used_ai"] is True
    assert res["truncated"] is True
    assert res["finish_reason"] == "length"
    assert res["summary_markdown"] == long_markdown.strip()
    assert res["notice"] is not None and "Ausgabelimit" in res["notice"]
    assert "Statischer Fallback" not in res["summary_markdown"]
    assert any("Ausgabelimit" in rec.message for rec in caplog.records)


def test_empty_content_on_length_retries_with_higher_max_tokens(monkeypatch) -> None:
    _configure_env(monkeypatch, NEAR_AI_STREAM="false", NEAR_AI_MAX_TOKENS="4000")
    seen_max_tokens: list[int] = []

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        seen_max_tokens.append(json["max_tokens"])
        if len(seen_max_tokens) == 1:
            return _FakeResponse(
                headers={"Content-Type": "application/json"},
                json_data={
                    "model": "claude-haiku-5-5",
                    "choices": [
                        {
                            "finish_reason": "length",
                            "message": {
                                "role": "assistant",
                                "reasoning_content": "Budget komplett im Reasoning verbraucht",
                                "content": "",
                            },
                        }
                    ],
                },
            )
        return _FakeResponse(
            headers={"Content-Type": "application/json"},
            json_data={
                "model": "claude-haiku-5-5",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": "### 1. System-Überblick\nVollständige Synthese nach Retry.",
                        },
                    }
                ],
            },
        )

    monkeypatch.setattr(requests, "post", fake_post)
    res = _call_near_ai("System", "User", "Fallback", perspective="counselor", module="western")

    assert seen_max_tokens == [4000, 8000]
    assert res["used_ai"] is True
    assert "Vollständige Synthese nach Retry." in res["summary_markdown"]


def test_multipart_content_blocks_extract_only_text(monkeypatch) -> None:
    _configure_env(monkeypatch, NEAR_AI_STREAM="false")

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        return _FakeResponse(
            headers={"Content-Type": "application/json"},
            json_data={
                "model": "claude-haiku-5-5",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "role": "assistant",
                            "content": [
                                {"type": "thinking", "text": "Internes Denken"},
                                {"type": "text", "text": "### 1. Klarer Abschnitt\n"},
                                {"type": "output_text", "text": "Sichtbarer Haupttext."},
                            ],
                        },
                    }
                ],
            },
        )

    monkeypatch.setattr(requests, "post", fake_post)
    res = _call_near_ai("System", "User", "Fallback", perspective="counselor", module="western")

    assert res["used_ai"] is True
    assert "### 1. Klarer Abschnitt" in res["summary_markdown"]
    assert "Sichtbarer Haupttext." in res["summary_markdown"]
    assert "Internes Denken" not in res["summary_markdown"]


def test_http_400_retries_without_unsupported_optional_param(monkeypatch) -> None:
    _configure_env(monkeypatch, NEAR_AI_STREAM="false", NEAR_AI_REASONING_EFFORT="low")
    bodies: list[dict[str, Any]] = []

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        bodies.append(dict(json))
        if len(bodies) == 1:
            return _FakeResponse(
                status_code=400,
                text='{"error":{"message":"reasoning_effort: Extra inputs are not permitted"}}',
            )
        return _FakeResponse(
            headers={"Content-Type": "application/json"},
            json_data={
                "model": "claude-haiku-5-5",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "Erfolgreicher Retry ohne reasoning_effort."},
                    }
                ],
            },
        )

    monkeypatch.setattr(requests, "post", fake_post)
    res = _call_near_ai("System", "User", "Fallback", perspective="counselor", module="western")

    assert len(bodies) == 2
    assert bodies[0].get("reasoning_effort") == "low"
    assert "reasoning_effort" not in bodies[1]
    assert res["used_ai"] is True
    assert "Erfolgreicher Retry" in res["summary_markdown"]


def test_timeout_logs_warning_and_sets_fallback_reason(monkeypatch, caplog) -> None:
    _configure_env(monkeypatch, NEAR_AI_TIMEOUT="75")
    seen_timeouts: list[Any] = []

    def fake_post(url, headers=None, json=None, timeout=None, stream=False):
        seen_timeouts.append(timeout)
        raise requests.ReadTimeout("read timed out")

    monkeypatch.setattr(requests, "post", fake_post)
    with caplog.at_level(logging.WARNING):
        res = _call_near_ai("System", "User", "Fallback-Text", perspective="counselor", module="western")

    assert seen_timeouts == [(15, 75)]
    assert res["used_ai"] is False
    assert res["fallback_reason"] == "timeout"
    assert "Fallback-Text" in res["summary_markdown"]
    assert any("reason=timeout" in rec.message for rec in caplog.records)
