"""Kimi Code CLI adapter — spawns kimi subprocess in --print + stream-json mode.

Unlike Claude CLI's long-lived stream-json process, Kimi CLI's --print mode
exits after each turn. We use --resume to continue sessions across turns.

Output format (line-delimited JSON):
  {"role":"assistant","content":[{"type":"think",...},{"type":"text",...}],"tool_calls":[...]}
  {"role":"tool","content":"...","tool_call_id":"..."}
  {"role":"assistant","content":[...]}

Stderr contains:
  To resume this session: kimi -r <session_id>
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import AsyncIterator
from uuid import uuid4

from .base import SessionInterface, SessionEvent, EventType, QuestionData

logger = logging.getLogger(__name__)

# Path to our MCP server, sibling of this file's parent (paper-lens-backend/).
_MCP_SERVER_PATH = str(Path(__file__).resolve().parent.parent / "mcp_server.py")

def _discover_kimi_cli() -> str:
    """Auto-discover Kimi CLI executable path."""
    # 1. Environment variable override
    env_path = os.environ.get("KIMI_CLI_PATH", "")
    if env_path and Path(env_path).exists():
        return env_path

    # 2. Windows: common VS Code installation paths
    if os.name == "nt":
        home = Path.home()
        candidates = [
            home / "AppData" / "Roaming" / "Code" / "User" / "globalStorage" / "moonshot-ai.kimi-code" / "bin" / "kimi" / "kimi.exe",
            home / ".vscode" / "extensions" / "moonshot-ai.kimi-code-0.5.10-win32-x64" / "bin" / "uv-wrapper" / "kimi",
        ]
        for c in candidates:
            if c.exists():
                return str(c)

    # 3. Fallback to PATH lookup
    return "kimi"


# Kimi CLI binary path (discovered at runtime)
_KIMI_CLI_PATH = _discover_kimi_cli()
logger.info(f"Kimi CLI path: {_KIMI_CLI_PATH}")


class KimiCLIAdapter(SessionInterface):
    """Kimi CLI subprocess driven via --print --output-format stream-json."""

    def __init__(self, working_dir: str):
        self.working_dir = working_dir
        self.session_id: str | None = None
        self.kimi_session_id: str | None = None
        self._event_queue: asyncio.Queue[SessionEvent] = asyncio.Queue()
        self._reader_task: asyncio.Task | None = None
        self._subscribers: int = 0
        self._input_tokens: int = 0
        self._output_tokens: int = 0

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """Rough token estimation: CJK chars ≈ 1 token, others ≈ 1 per 2 chars."""
        if not text:
            return 0
        chinese = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
        return chinese + (len(text) - chinese) // 2

    async def start(self, prompt: str) -> str:
        self.session_id = str(uuid4())
        self._input_tokens = self._estimate_tokens(prompt)
        self._output_tokens = 0
        await self._spawn_kimi(prompt)
        return self.session_id

    async def send_message(self, message: str) -> None:
        """Send a follow-up user message by spawning a resumed kimi process."""
        self._input_tokens += self._estimate_tokens(message)
        await self._spawn_kimi(message, resume=True)

    async def events(self) -> AsyncIterator[SessionEvent]:
        while True:
            event = await self._event_queue.get()
            yield event
            if event.type in (EventType.DONE, EventType.ERROR):
                break

    async def stop(self) -> None:
        await self._cleanup_process()
        await self._event_queue.put(SessionEvent(type=EventType.DONE))

    # ── internals ────────────────────────────────────────────────────────

    async def _spawn_kimi(self, message: str, resume: bool = False) -> None:
        backend_port = int(os.environ.get("PORT", 8765))
        # Windows doesn't have 'python3' command; use sys.executable
        python_cmd = sys.executable if os.name == "nt" else "python3"
        mcp_server_path = _MCP_SERVER_PATH
        if os.name == "nt":
            # Use forward slashes so JSON doesn't need backslash escaping,
            # which gets mangled by Windows cmdline argument parsing (\\ -> \).
            python_cmd = python_cmd.replace("\\", "/")
            mcp_server_path = mcp_server_path.replace("\\", "/")
        cmd = [
            _KIMI_CLI_PATH,
            "--print",
            "--output-format", "stream-json",
        ]
        # Windows: MCP config causes kimi to hang when spawning the MCP
        # subprocess. Disable MCP on Windows for now.
        # Linux/macOS: keep MCP for AskUserQuestion support.
        if os.name != "nt":
            mcp_config = {
                "mcpServers": {
                    "paper_lens": {
                        "command": python_cmd,
                        "args": [mcp_server_path],
                        "env": {
                            "PAPER_LENS_SESSION_ID": self.session_id or "",
                            "PAPER_LENS_BACKEND": f"http://localhost:{backend_port}",
                        },
                    }
                }
            }
            cmd.extend(["--mcp-config", json.dumps(mcp_config, ensure_ascii=False)])
        if resume and self.kimi_session_id:
            cmd.extend(["--resume", self.kimi_session_id])

        logger.info(f"Spawning kimi (stream-json + MCP paper_lens): session={self.session_id} resume={resume}")

        # Cancel any previous reader before starting a new turn
        await self._cleanup_process()

        if os.name == "nt":
            # Windows: asyncio PIPE stdin causes kimi to hang / not read.
            # Workaround: use create_subprocess_exec (avoids CMD quoting issues)
            # with an open file object passed as stdin (avoids PIPE).
            import subprocess as _sp
            import tempfile

            # Write prompt to temp file.
            # Windows: Kimi CLI's stdin is decoded with the system codepage (GBK
            # on Chinese Windows) regardless of PYTHONIOENCODING, so we MUST use
            # GBK here.  Characters not supported by GBK (e.g. emoji) are replaced
            # with '?'.
            # Sanitize message to GBK-safe chars: Kimi CLI (PyInstaller) uses
            # the system codepage (GBK) internally and crashes on unencodable chars.
            safe_message = message.encode("gbk", errors="replace").decode("gbk")
            with tempfile.NamedTemporaryFile(
                mode='w', suffix='.txt', delete=False, encoding='gbk', errors='replace'
            ) as f:
                f.write(safe_message + "\n")
                f.flush()
                input_file = f.name

            # Pass open file as stdin so kimi reads from real file handle.
            # Keep the file object alive until process ends.
            self._stdin_file = open(input_file, 'r', encoding='gbk')
            # Force UTF-8 for stdio via PYTHONUTF8=1.  PYTHONIOENCODING alone
            # is ignored by the PyInstaller-packaged kimi executable on Windows.
            # PYTHONUTF8=1 enables the UTF-8 mode for stdio, locale, and
            # filesystem encoding.  On modern Windows (10 1903+) NTFS filenames
            # are UTF-16 and the W-API is used, so UTF-8 mode is safe.
            # Do NOT set PYTHONLEGACYWINDOWSSTDIO at all; any non-empty value
            # enables legacy code-page mode (GBK) which breaks stdout.
            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            env["PYTHONIOENCODING"] = "utf-8"
            env.pop("PYTHONLEGACYWINDOWSSTDIO", None)
            self.process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=self._stdin_file,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_dir,
                creationflags=_sp.CREATE_NO_WINDOW,
                env=env,
            )
        else:
            self.process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.working_dir,
            )
            # Send message via stdin
            stdin_line = (message + "\n").encode("utf-8")
            try:
                self.process.stdin.write(stdin_line)
                await self.process.stdin.drain()
                self.process.stdin.close()
            except (BrokenPipeError, ConnectionResetError) as e:
                logger.warning(f"stdin write failed (kimi likely exited): {e}")

        logger.info(f"Process started: pid={self.process.pid}")
        self._reader_task = asyncio.create_task(self._read_output())

    async def _read_output(self) -> None:
        """Read stream-json output from kimi and parse into events."""
        if not self.process or not self.process.stdout:
            return

        async def _read_stderr() -> str:
            """Consume stderr concurrently so the OS pipe buffer never blocks Kimi."""
            try:
                data = await self.process.stderr.read()
                try:
                    return data.decode("utf-8").strip()
                except UnicodeDecodeError:
                    return data.decode("gbk", errors="replace").strip()
            except Exception:
                return ""

        stderr_task = asyncio.create_task(_read_stderr())
        stderr_text = ""

        try:
            async for raw_line in self.process.stdout:
                try:
                    line = raw_line.decode("utf-8").strip()
                except UnicodeDecodeError:
                    try:
                        line = raw_line.decode("gbk", errors="replace").strip()
                    except Exception:
                        line = raw_line.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                logger.debug(f"kimi stdout: {line[:200]}")

                # Check for error messages (non-JSON) in stdout
                if line.startswith("Unknown error:") or "Error serializing to JSON" in line:
                    logger.error(f"Kimi internal error: {line}")
                    await self._event_queue.put(
                        SessionEvent(type=EventType.ERROR, data=line)
                    )
                    continue

                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    logger.warning(f"Non-JSON stdout: {line[:100]}")
                    continue
                parsed_events = self._parse_event(data)
                if parsed_events:
                    logger.info(f"Parsed {len(parsed_events)} events from kimi: {[e.type for e in parsed_events]}")
                for event in parsed_events:
                    if event.type == EventType.TOOL_RESULT and isinstance(event.data, dict):
                        self._input_tokens += self._estimate_tokens(str(event.data.get("content", "")))
                    await self._event_queue.put(event)

            # stdout drained — now collect stderr
            stderr_text = await stderr_task
            logger.info(f"stderr collected, length={len(stderr_text)}")
            if stderr_text:
                match = re.search(r'To resume this session: kimi -r ([0-9a-f-]+)', stderr_text)
                if match:
                    self.kimi_session_id = match.group(1)
                    logger.info(f"Kimi session id: {self.kimi_session_id}")
                else:
                    logger.debug(f"Kimi stderr: {stderr_text[:200]}")

            return_code = await self.process.wait()
            logger.info(f"Kimi exited with code {return_code}")
            if return_code != 0:
                logger.warning(f"Kimi exited with code {return_code}")
                if stderr_text and "Error serializing to JSON" not in stderr_text:
                    logger.error(f"Kimi stderr: {stderr_text[:500]}")
                await self._event_queue.put(
                    SessionEvent(
                        type=EventType.ERROR,
                        data=f"Kimi CLI exited with code {return_code}. {stderr_text[:500]}",
                    )
                )
                return

            # Turn is complete — emit estimated usage (Kimi CLI doesn't provide usage data)
            await self._event_queue.put(SessionEvent(
                type=EventType.USAGE,
                data={
                    "input_tokens": max(0, self._input_tokens),
                    "output_tokens": max(0, self._output_tokens),
                },
            ))
            logger.info("Pushing TURN_DONE to event queue")
            await self._event_queue.put(SessionEvent(type=EventType.TURN_DONE))

        except Exception as e:
            logger.error(f"Error reading kimi output: {e}")
            await self._event_queue.put(
                SessionEvent(type=EventType.ERROR, data=str(e))
            )
        finally:
            stderr_task.cancel()
            try:
                await stderr_task
            except asyncio.CancelledError:
                pass
            # Close stdin temp file handle on Windows
            stdin_file = getattr(self, "_stdin_file", None)
            if stdin_file:
                try:
                    stdin_file.close()
                except Exception:
                    pass
                self._stdin_file = None

    def _parse_event(self, data: dict) -> list[SessionEvent]:
        """Parse a single kimi stream-json line into SessionEvents."""
        events = []
        role = data.get("role")

        if role == "assistant":
            content_blocks = data.get("content", [])
            # Defensive: content may be a plain string in edge cases
            if isinstance(content_blocks, str):
                if content_blocks:
                    events.append(SessionEvent(
                        type=EventType.TEXT_DELTA, data=content_blocks
                    ))
            elif isinstance(content_blocks, list):
                for block in content_blocks:
                    if not isinstance(block, dict):
                        continue
                    block_type = block.get("type")
                    if block_type == "think":
                        think_text = block.get("think", "")
                        if think_text:
                            events.append(SessionEvent(
                                type=EventType.THINKING_DELTA, data=think_text
                            ))
                    elif block_type == "text":
                        text = block.get("text", "")
                        if text:
                            events.append(SessionEvent(
                                type=EventType.TEXT_DELTA, data=text
                            ))
                            self._output_tokens += self._estimate_tokens(text)

            # Usage metadata (if present on the assistant turn)
            usage = data.get("usage")
            if usage and isinstance(usage, dict):
                logger.info(f"kimi usage raw: {usage}")
                # Normalize to input_tokens/output_tokens regardless of source field names
                normalized = {
                    "input_tokens": (
                        usage.get("input_tokens")
                        or usage.get("prompt_tokens")
                        or 0
                    ),
                    "output_tokens": (
                        usage.get("output_tokens")
                        or usage.get("completion_tokens")
                        or 0
                    ),
                }
                events.append(SessionEvent(type=EventType.USAGE, data=normalized))

            # Tool calls
            tool_calls = data.get("tool_calls", [])
            for tc in tool_calls:
                if not isinstance(tc, dict):
                    continue
                func = tc.get("function", {}) or {}
                tool_name = func.get("name", "") if isinstance(func, dict) else ""
                tool_input = {}
                try:
                    args = func.get("arguments", "{}") if isinstance(func, dict) else "{}"
                    tool_input = json.loads(args)
                except (json.JSONDecodeError, AttributeError):
                    pass
                tool_id = tc.get("id", "")

                # Map MCP ask_user to QUESTION event.
                # NOTE: For Kimi CLI, the QUESTION event is already pushed to
                # the queue by server.py's mcp_ask_user endpoint (which blocks
                # on the Future). We skip the duplicate here to avoid double
                # question popups in the UI.
                if tool_name == "ask_user" or tool_name == "mcp__paper_lens__ask_user":
                    questions = tool_input.get("questions", []) if isinstance(tool_input, dict) else []
                    logger.info(f"[MCP-AUQ] ask_user invoked: questions={len(questions)} (suppressed duplicate QUESTION event)")
                    # Skip TOOL_USE emit too — the user sees the question popup.
                    continue

                if tool_name in ("Write", "Edit"):
                    file_path = tool_input.get("file_path", "") if isinstance(tool_input, dict) else ""
                    if file_path:
                        events.append(SessionEvent(
                            type=EventType.FILE_SAVED,
                            data={"path": file_path, "tool": tool_name}
                        ))

                events.append(SessionEvent(
                    type=EventType.TOOL_USE,
                    data={"tool": tool_name, "input": tool_input, "id": tool_id},
                ))

        elif role == "tool":
            tool_id = data.get("tool_call_id", "")
            content = data.get("content", "")
            # Normalize list-of-dicts content to plain text
            if isinstance(content, list):
                parts = []
                for p in content:
                    if isinstance(p, dict):
                        parts.append(p.get("text", ""))
                    else:
                        parts.append(str(p))
                content = "\n".join(parts)
            elif not isinstance(content, str):
                content = str(content)
            events.append(SessionEvent(
                type=EventType.TOOL_RESULT,
                data={"id": tool_id, "content": content, "is_error": False},
            ))

        return events

    async def _cleanup_process(self) -> None:
        if self._reader_task and not self._reader_task.done():
            self._reader_task.cancel()
            try:
                await self._reader_task
            except asyncio.CancelledError:
                pass
        self._reader_task = None

        if getattr(self, "process", None):
            try:
                if self.process.returncode is None:
                    self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5.0)
            except (asyncio.TimeoutError, ProcessLookupError):
                try:
                    self.process.kill()
                except ProcessLookupError:
                    pass
            self.process = None

        # Close stdin temp file handle on Windows
        stdin_file = getattr(self, "_stdin_file", None)
        if stdin_file:
            try:
                stdin_file.close()
            except Exception:
                pass
            self._stdin_file = None
