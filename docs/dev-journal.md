# Paper-Lens for Kimi Code — 开发日志

## 适配目标

将 [paper-lens](https://github.com/nekoneko0831/paper-lens) 从 Claude Code CLI 迁移到 Kimi Code CLI，保留完整的 Web UI 和 Skill 功能。

## 关键差异

| 维度 | Claude Code | Kimi Code |
|------|-------------|-----------|
| 子进程模式 | 长连接 `claude -p --input-format stream-json` | 每轮独立 `kimi --print --output-format stream-json` |
| Session 保持 | stdin 保持打开，写入新消息 | `--resume <session_id>` 每轮 spawn 新进程 |
| 工具调用 | `AskUserQuestion` 需 MCP 替代 | 同样需要 MCP 替代（`mcp__paper_lens__ask_user`） |
| Skill 触发 | `/paper-lens <source>` | 无内置 slash command，需完整 prompt |

## 后端改动

### adapters/kimi_cli.py
- 每轮 spawn 新的 `kimi` 子进程
- 通过 stderr 提取 `To resume this session: kimi -r <uuid>` 获取 session ID
- 使用 `--mcp-config` 注册 MCP 服务器
- `--print` 模式下工具自动批准，依赖 MCP 实现真正的用户等待

### server.py
- 导入 `KimiCLIAdapter` 替代 `ClaudeCLIAdapter`
- 保留 `/api/resume-session` 端点，参数改为 `cli_session_id`
- `_build_prompt` 保留 `/paper-lens` 前缀以兼容测试和习惯，追加完整约束说明
- 新增 `_extract_pdf_text_sync`，上传/下载后自动提取文本
- 新增 `/api/config` 管理 Kimi CLI 配置
- `VENV_PYTHON` 跨平台探测（Windows `.venv/Scripts/python.exe`）

### mcp_server.py
- 无改动，stdio JSON-RPC 协议与 Kimi CLI 兼容

## 前端改动

- `api.ts` 新增 `resumeSession()` 和 `getConfig()`/`updateConfig()`
- `dev-with-backend.mjs` 跨平台 venv 路径
- 其余组件无改动，SSE 事件格式与 Claude 版本保持一致

## 已知限制

- Kimi CLI 每轮 spawn 新进程，有约 1-2 秒启动延迟（vs Claude 长连接）
- 流式输出为每轮一次性返回，前端打字机效果取决于每轮消息长度
- 工具调用结果中的图片/文件内容在 JSON 序列化时可能较大
