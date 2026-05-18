"use client";

import * as React from "react";
import { Compass, Sparkles, Download, Settings, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { api, DashboardPaper } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { PaperCard } from "./paper-card";
import { PaperSearch } from "./paper-search";
import { SettingsPanel } from "./settings-panel";

interface DashboardViewProps {
  onSelectPaper: (paper: DashboardPaper) => void;
}

export function DashboardView({ onSelectPaper }: DashboardViewProps) {
  const [papers, setPapers] = React.useState<DashboardPaper[]>([]);
  const [loading, setLoading] = React.useState(false);
  const [crawling, setCrawling] = React.useState(false);
  const [settingsOpen, setSettingsOpen] = React.useState(false);
  const [activeTab, setActiveTab] = React.useState<"feed" | "recommend">("feed");

  async function loadPapers(opts: {
    search?: string;
    categories?: string;
    liked_only?: boolean;
    bookmarked_only?: boolean;
    recent_days?: number | null;
  } = {}) {
    setLoading(true);
    try {
      const res = await api.listPapersDb(opts);
      setPapers(res.papers);
    } catch (err) {
      toast.error("加载论文失败");
    } finally {
      setLoading(false);
    }
  }

  async function loadRecommendations() {
    setLoading(true);
    try {
      const res = await api.getRecommendations(30);
      setPapers(res.papers);
    } catch (err) {
      toast.error("加载推荐失败");
    } finally {
      setLoading(false);
    }
  }

  async function handleCrawl() {
    setCrawling(true);
    try {
      const res = await api.crawlPapers(undefined, 20);
      toast.success(`成功抓取 ${res.count} 篇论文`);
      loadPapers();
    } catch (err) {
      toast.error("抓取失败");
    } finally {
      setCrawling(false);
    }
  }

  React.useEffect(() => {
    loadPapers();
  }, []);

  function handleSearch(query: string, filters: { categories: string[]; mode: string }) {
    loadPapers({
      search: query,
      categories: filters.categories.join(","),
      liked_only: filters.mode === "liked",
      bookmarked_only: filters.mode === "bookmarked",
      recent_days: filters.mode === "recent" ? 7 : null,
    });
  }

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="flex h-12 shrink-0 items-center justify-between border-b border-border/60 bg-card/40 px-4 backdrop-blur">
        <div className="flex items-center gap-3">
          <Compass className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold">论文发现</span>
          <div className="ml-2 flex rounded-lg border border-border/60 bg-background p-0.5">
            <button
              onClick={() => {
                setActiveTab("feed");
                loadPapers();
              }}
              className={`rounded-md px-3 py-1 text-xs transition-colors ${
                activeTab === "feed" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              全部
            </button>
            <button
              onClick={() => {
                setActiveTab("recommend");
                loadRecommendations();
              }}
              className={`rounded-md px-3 py-1 text-xs transition-colors ${
                activeTab === "recommend" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground"
              }`}
            >
              <Sparkles className="mr-1 inline h-3 w-3" />
              推荐
            </button>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="h-8 gap-1.5 text-xs"
            onClick={handleCrawl}
            disabled={crawling}
          >
            {crawling ? <Loader2 className="h-3 w-3 animate-spin" /> : <Download className="h-3 w-3" />}
            抓取 ArXiv
          </Button>
          <Button
            variant="ghost"
            size="sm"
            className="h-8 gap-1.5 text-xs"
            onClick={() => setSettingsOpen(true)}
          >
            <Settings className="h-3.5 w-3.5" />
            设置
          </Button>
        </div>
      </div>

      {/* Search */}
      <div className="shrink-0 border-b border-border/60 px-4 py-3">
        <PaperSearch onSearch={handleSearch} loading={loading} />
      </div>

      {/* Paper Grid */}
      <div className="flex-1 overflow-y-auto p-4">
        {papers.length === 0 && !loading ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-muted-foreground">
            <Compass className="h-10 w-10 opacity-20" />
            <p className="text-sm">还没有论文</p>
            <Button size="sm" variant="outline" onClick={handleCrawl} disabled={crawling}>
              {crawling ? "抓取中..." : "从 ArXiv 抓取"}
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {papers.map((paper) => (
              <PaperCard
                key={paper.id}
                paper={paper}
                onSelect={onSelectPaper}
                onDelete={(id) => setPapers((prev) => prev.filter((p) => p.id !== id))}
                onUpdate={(updated) =>
                  setPapers((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
                }
              />
            ))}
          </div>
        )}
      </div>

      {/* Settings Dialog */}
      <Dialog open={settingsOpen} onOpenChange={setSettingsOpen}>
        <DialogContent className="sm:max-w-[480px]">
          <DialogHeader>
            <DialogTitle className="text-base">偏好设置</DialogTitle>
          </DialogHeader>
          <SettingsPanel />
        </DialogContent>
      </Dialog>
    </div>
  );
}
