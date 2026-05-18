# Changelog

## v2.0.0 (2026-05-15)

### New Features
- **Kimi Code CLI 适配**：将后端从 Claude Code CLI 迁移到 Kimi Code CLI，使用 `kimi --print --output-format stream-json` 模式驱动会话。
- **跨平台支持**：修复 Windows 和 Linux 下的 venv Python 路径探测、`open_external` 平台兼容、CORS 放宽。
- **PDF 自动提取**：上传/下载 PDF 后自动提取全文文本到 `extracted-text.md`，无需手动触发。
- **Kimi CLI 配置管理**：新增 `/api/config` 端点，支持在 Web UI 中查看和设置 Kimi API Key。
- **双后端兼容**：保留 `ClaudeCLIAdapter`，`adapters/__init__.py` 同时导出 Claude 和 Kimi 适配器，便于后续切换。

### Improvements
- `_build_prompt` 保留 `/paper-lens` 标识前缀，兼容原有测试和 skill 调用习惯。
- `resume-session` API 参数统一为 `cli_session_id`，不再依赖 `claude_session_id` 命名。
- 前端 `api.ts` 新增 `resumeSession` 方法，支持会话恢复。
- 后端注释统一为 CLI 通用描述，消除硬编码的 "Claude" 引用。

### Tests
- `test_adapters.py` 全面替换为 `KimiCLIAdapter` 事件解析测试。
- `test_server.py` 所有 mock 从 `ClaudeCLIAdapter` 更新为 `KimiCLIAdapter`。

## v1.4.0 (2026-05-04) — 原始 Paper-Lens

### Fixes
- Replaced the old Web UI Claude bridge with a long-lived `claude -p --input-format stream-json` subprocess.
- Added a small MCP back-channel for structured user questions.
- Hardened Markdown rendering and session history sanitization.

## v1.3.0 (2026-04-25) — 原始 Paper-Lens

### New Features
- **Web UI shipped** — FastAPI backend + Next.js frontend.
- **Phase -1 environment probe** — Auto-detects running Web UI.

## v1.2.0 (2026-04-17) — 原始 Paper-Lens

### New Features
- **Batch Search** & **Batch Download** modes.
- **PDF export** with style selection.

## v1.0.0 (2026-02-26) — 原始 Paper-Lens

Initial open-source release with Speed Read, Deep Learn, and Present modes.
