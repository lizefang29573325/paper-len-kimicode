import { Paper, PaperDetail, Mode } from "./types";

export interface DashboardPaper {
  id: string;
  title: string;
  abstract: string;
  authors: string[];
  categories: string[];
  source_url: string;
  pdf_path: string | null;
  published_at: string | null;
  created_at: string | null;
  liked: boolean;
  bookmarked: boolean;
  view_count: number;
}

export interface ChatMessage {
  id: number;
  session_id: string;
  paper_id: string;
  role: string;
  content: string;
  created_at: string;
}

export interface UserPreferences {
  id: number;
  interests: string[];
  categories: string[];
  updated_at: string | null;
}

export const BACKEND_BASE =
  typeof window !== "undefined"
    ? (process.env.NEXT_PUBLIC_BACKEND_URL ?? "")
    : "";

function url(path: string): string {
  return `${BACKEND_BASE}${path}`;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url(path), init);
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new ApiError(res.status, `${res.status} ${res.statusText}: ${text.slice(0, 200)}`);
  }
  return (await res.json()) as T;
}

export const api = {
  async listPapers(): Promise<{ papers: Paper[] }> {
    return jsonFetch("/api/papers");
  },

  async getPaperDetail(name: string): Promise<PaperDetail> {
    return jsonFetch(`/api/paper/${encodeURIComponent(name)}`);
  },

  async uploadPdf(file: File, name = ""): Promise<{ paper_name: string; pdf_path: string }> {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("name", name);
    return jsonFetch("/api/upload", { method: "POST", body: fd });
  },

  async downloadPdf(paperName: string, url: string): Promise<{ ok: boolean; path: string; size: number }> {
    const fd = new FormData();
    fd.append("paper_name", paperName);
    fd.append("url", url);
    return jsonFetch("/api/download-pdf", { method: "POST", body: fd });
  },

  async renamePaper(oldName: string, newName: string) {
    const fd = new FormData();
    fd.append("old_name", oldName);
    fd.append("new_name", newName);
    return jsonFetch<{ ok: boolean; old_name: string; new_name: string }>("/api/rename-paper", {
      method: "POST",
      body: fd,
    });
  },

  async getFileContent(paperName: string, filePath: string): Promise<{ content: string; path: string }> {
    return jsonFetch(`/api/file-content/${encodeURIComponent(paperName)}/${filePath}`);
  },

  fileUrl(paperName: string, filePath: string): string {
    return url(`/api/files/${encodeURIComponent(paperName)}/${filePath}`);
  },

  async startSession(
    paperName: string,
    mode: Mode,
    opts: { pdf_url?: string; message?: string } = {}
  ): Promise<{ session_id: string }> {
    const fd = new FormData();
    fd.append("paper_name", paperName);
    fd.append("mode", mode);
    fd.append("pdf_url", opts.pdf_url ?? "");
    fd.append("message", opts.message ?? "");
    return jsonFetch("/api/start-session", { method: "POST", body: fd });
  },

  async sendMessage(sessionId: string, text: string) {
    return jsonFetch<{ ok: boolean }>(`/api/answer/${sessionId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type: "message", text }),
    });
  },

  async stopSession(sessionId: string) {
    return jsonFetch<{ ok: boolean; stopped: boolean }>(`/api/stop-session/${sessionId}`, {
      method: "POST",
    });
  },

  async resumeSession(paperName: string, cliSessionId: string) {
    const fd = new FormData();
    fd.append("paper_name", paperName);
    fd.append("cli_session_id", cliSessionId);
    return jsonFetch<{ session_id: string; resumed: boolean }>("/api/resume-session", {
      method: "POST",
      body: fd,
    });
  },

  async sendAnswer(sessionId: string, answers: Record<string, string | string[]>) {
    return jsonFetch<{ ok: boolean }>(`/api/answer/${sessionId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type: "answer", data: answers }),
    });
  },

  async openExternal(paperName: string, fileName: string, target: "finder" | "ide") {
    const fd = new FormData();
    fd.append("paper_name", paperName);
    fd.append("file_name", fileName);
    fd.append("target", target);
    return jsonFetch<{ ok: boolean }>("/api/open-external", { method: "POST", body: fd });
  },

  async saveFile(paperName: string, fileName: string, content: string) {
    const fd = new FormData();
    fd.append("paper_name", paperName);
    fd.append("file_name", fileName);
    fd.append("content", content);
    return jsonFetch<{ ok: boolean; path: string; size: number }>("/api/save-file", {
      method: "POST",
      body: fd,
    });
  },

  async getConfig(): Promise<{
    kimi_config_path: string;
    has_api_key: boolean;
    api_key_masked: string | null;
    has_oauth: boolean;
    auth_method: string;
  }> {
    return jsonFetch("/api/config");
  },

  async updateConfig(apiKey: string): Promise<{ ok: boolean; auth_method: string }> {
    const fd = new FormData();
    fd.append("api_key", apiKey);
    return jsonFetch("/api/config", { method: "POST", body: fd });
  },

  // ── Dashboard v2.0 APIs ─────────────────────────────────────────────

  async listPapersDb(opts: {
    search?: string;
    categories?: string;
    liked_only?: boolean;
    bookmarked_only?: boolean;
    recent_days?: number | null;
  } = {}): Promise<{ papers: DashboardPaper[] }> {
    const params = new URLSearchParams();
    if (opts.search) params.set("search", opts.search);
    if (opts.categories) params.set("categories", opts.categories);
    if (opts.liked_only) params.set("liked_only", "true");
    if (opts.bookmarked_only) params.set("bookmarked_only", "true");
    if (opts.recent_days != null) params.set("recent_days", String(opts.recent_days));
    return jsonFetch(`/api/papers-db?${params.toString()}`);
  },

  async getPaperDb(paperId: string): Promise<DashboardPaper> {
    return jsonFetch(`/api/papers-db/${encodeURIComponent(paperId)}`);
  },

  async interactPaper(paperId: string, type: "like" | "bookmark" | "view" | "dismiss") {
    return jsonFetch<{ interaction: unknown; paper: DashboardPaper }>(
      `/api/papers-db/${encodeURIComponent(paperId)}/interact`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type }),
      }
    );
  },

  async crawlPapers(categories?: string[], max_results?: number) {
    return jsonFetch<{ success: boolean; count: number; papers: DashboardPaper[] }>(
      "/api/papers-db/crawl",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ categories, max_results }),
      }
    );
  },

  async importArxiv(arxivId: string): Promise<DashboardPaper> {
    return jsonFetch("/api/papers-db/import-arxiv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ arxiv_id: arxivId }),
    });
  },

  async deletePaperDb(paperId: string) {
    return jsonFetch<{ ok: boolean }>(`/api/papers-db/${encodeURIComponent(paperId)}`, {
      method: "DELETE",
    });
  },

  async getRecommendations(limit?: number): Promise<{ papers: DashboardPaper[] }> {
    const params = new URLSearchParams();
    if (limit != null) params.set("limit", String(limit));
    return jsonFetch(`/api/recommendations?${params.toString()}`);
  },

  async getUserPreferences(): Promise<UserPreferences> {
    return jsonFetch("/api/user/preferences");
  },

  async updateUserPreferences(payload: { interests?: string[]; categories?: string[] }) {
    return jsonFetch<UserPreferences>("/api/user/preferences", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  async getChatHistory(paperId?: string, sessionId?: string): Promise<{ history: ChatMessage[] }> {
    const params = new URLSearchParams();
    if (paperId) params.set("paper_id", paperId);
    if (sessionId) params.set("session_id", sessionId);
    return jsonFetch(`/api/chat-history?${params.toString()}`);
  },

  async saveChatMessage(sessionId: string, paperId: string, role: string, content: string) {
    return jsonFetch<ChatMessage>("/api/chat-history", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, paper_id: paperId, role, content }),
    });
  },

  async clearChatHistory(paperId?: string) {
    const params = new URLSearchParams();
    if (paperId) params.set("paper_id", paperId);
    return jsonFetch<{ cleared: number }>(`/api/chat-history?${params.toString()}`, {
      method: "DELETE",
    });
  },
};
