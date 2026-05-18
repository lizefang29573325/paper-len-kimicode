"""Tests for adapter event parsing."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from adapters.base import EventType, QuestionData
from adapters.kimi_cli import KimiCLIAdapter


class TestKimiEventParsing:
    """Test KimiCLIAdapter._parse_event with real stream-json formats."""

    def setup_method(self):
        self.adapter = KimiCLIAdapter(working_dir="/tmp")

    def test_parse_assistant_text_delta(self):
        """assistant role with text content block emits TEXT_DELTA."""
        data = {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "这篇论文提出了一个新框架"}
            ],
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 1
        assert events[0].type == EventType.TEXT_DELTA
        assert events[0].data == "这篇论文提出了一个新框架"

    def test_parse_assistant_think_delta(self):
        """assistant role with think content block emits THINKING_DELTA."""
        data = {
            "role": "assistant",
            "content": [
                {"type": "think", "think": "正在思考..."}
            ],
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 1
        assert events[0].type == EventType.THINKING_DELTA
        assert events[0].data == "正在思考..."

    def test_parse_assistant_mixed_blocks(self):
        """Multiple content blocks emit separate events."""
        data = {
            "role": "assistant",
            "content": [
                {"type": "text", "text": "分析结果如下"},
                {"type": "think", "think": "推理中..."},
                {"type": "text", "text": "结论"},
            ],
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 3
        assert events[0].type == EventType.TEXT_DELTA
        assert events[1].type == EventType.THINKING_DELTA
        assert events[2].type == EventType.TEXT_DELTA

    def test_parse_tool_use_with_file_write(self):
        """Tool use for Write emits FILE_SAVED + TOOL_USE."""
        data = {
            "role": "assistant",
            "content": [],
            "tool_calls": [
                {
                    "function": {
                        "name": "Write",
                        "arguments": '{"file_path": "/path/to/paper-notes/test/deep-learn.md", "content": "# Notes"}',
                    },
                    "id": "tool-1",
                }
            ],
        }
        events = self.adapter._parse_event(data)
        assert any(e.type == EventType.FILE_SAVED for e in events)
        file_event = next(e for e in events if e.type == EventType.FILE_SAVED)
        assert file_event.data["path"] == "/path/to/paper-notes/test/deep-learn.md"
        tool_event = next(e for e in events if e.type == EventType.TOOL_USE)
        assert tool_event.data["tool"] == "Write"

    def test_parse_tool_result(self):
        """tool role emits TOOL_RESULT."""
        data = {
            "role": "tool",
            "tool_call_id": "tool-1",
            "content": "文件已保存",
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 1
        assert events[0].type == EventType.TOOL_RESULT
        assert events[0].data["id"] == "tool-1"
        assert events[0].data["content"] == "文件已保存"

    def test_parse_tool_result_list_content(self):
        """tool role with list content normalizes to text."""
        data = {
            "role": "tool",
            "tool_call_id": "tool-1",
            "content": [{"text": "part1"}, {"text": "part2"}],
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 1
        assert events[0].type == EventType.TOOL_RESULT
        assert "part1" in events[0].data["content"]
        assert "part2" in events[0].data["content"]

    def test_parse_mcp_ask_user_suppressed(self):
        """mcp__paper_lens__ask_user tool call is suppressed to avoid duplicate questions."""
        data = {
            "role": "assistant",
            "content": [],
            "tool_calls": [
                {
                    "function": {
                        "name": "mcp__paper_lens__ask_user",
                        "arguments": '{"questions": [{"question": "选择术语", "options": [{"label": "全部"}], "multiSelect": True}]}',
                    },
                    "id": "tool-2",
                }
            ],
        }
        events = self.adapter._parse_event(data)
        # Should be fully suppressed (no QUESTION, no TOOL_USE)
        assert len(events) == 0

    def test_parse_content_string_fallback(self):
        """Content as plain string emits TEXT_DELTA."""
        data = {
            "role": "assistant",
            "content": "纯字符串内容",
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 1
        assert events[0].type == EventType.TEXT_DELTA
        assert events[0].data == "纯字符串内容"

    def test_parse_empty_content(self):
        """Empty content produces no events."""
        data = {
            "role": "assistant",
            "content": [],
        }
        events = self.adapter._parse_event(data)
        assert len(events) == 0

    def test_parse_unknown_role_returns_empty(self):
        """Unknown role produces no events."""
        data = {"role": "system", "content": "hello"}
        events = self.adapter._parse_event(data)
        assert len(events) == 0
