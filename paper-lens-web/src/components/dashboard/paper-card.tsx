"use client";

import * as React from "react";
import { Heart, Bookmark, MessageSquare, ExternalLink, Trash2, Eye } from "lucide-react";
import { cn } from "@/lib/utils";
import { api, DashboardPaper } from "@/lib/api";
import { toast } from "sonner";

interface PaperCardProps {
  paper: DashboardPaper;
  onSelect?: (paper: DashboardPaper) => void;
  onDelete?: (paperId: string) => void;
  onUpdate?: (paper: DashboardPaper) => void;
}

export function PaperCard({ paper, onSelect, onDelete, onUpdate }: PaperCardProps) {
  const [isExpanded, setIsExpanded] = React.useState(false);
  const [localPaper, setLocalPaper] = React.useState(paper);

  React.useEffect(() => {
    setLocalPaper(paper);
  }, [paper.id]);

  const authors = localPaper.authors || [];
  const categories = localPaper.categories || [];
  const abstract = localPaper.abstract || "";

  async function handleLike(e: React.MouseEvent) {
    e.stopPropagation();
    try {
      const res = await api.interactPaper(localPaper.id, "like");
      setLocalPaper(res.paper);
      onUpdate?.(res.paper);
    } catch (err) {
      toast.error("操作失败");
    }
  }

  async function handleBookmark(e: React.MouseEvent) {
    e.stopPropagation();
    try {
      const res = await api.interactPaper(localPaper.id, "bookmark");
      setLocalPaper(res.paper);
      onUpdate?.(res.paper);
    } catch (err) {
      toast.error("操作失败");
    }
  }

  async function handleDelete(e: React.MouseEvent) {
    e.stopPropagation();
    if (!confirm("确定要删除这篇论文吗？")) return;
    try {
      await api.deletePaperDb(localPaper.id);
      onDelete?.(localPaper.id);
      toast.success("已删除");
    } catch (err) {
      toast.error("删除失败");
    }
  }

  return (
    <div
      className={cn(
        "group relative flex flex-col gap-3 rounded-xl border border-border/60 bg-card p-4 transition-all",
        "hover:border-primary/30 hover:shadow-sm"
      )}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <h3
          className="cursor-pointer text-sm font-semibold leading-snug text-foreground hover:text-primary"
          onClick={() => onSelect?.(localPaper)}
        >
          {localPaper.title}
        </h3>
        <div className="flex shrink-0 items-center gap-1">
          <button
            onClick={handleLike}
            className={cn(
              "rounded-md p-1.5 transition-colors",
              localPaper.liked
                ? "text-red-500 hover:bg-red-50"
                : "text-muted-foreground hover:bg-accent hover:text-foreground"
            )}
            title={localPaper.liked ? "取消喜欢" : "喜欢"}
          >
            <Heart className={cn("h-3.5 w-3.5", localPaper.liked && "fill-current")} />
          </button>
          <button
            onClick={handleBookmark}
            className={cn(
              "rounded-md p-1.5 transition-colors",
              localPaper.bookmarked
                ? "text-amber-500 hover:bg-amber-50"
                : "text-muted-foreground hover:bg-accent hover:text-foreground"
            )}
            title={localPaper.bookmarked ? "取消收藏" : "收藏"}
          >
            <Bookmark className={cn("h-3.5 w-3.5", localPaper.bookmarked && "fill-current")} />
          </button>
          <button
            onClick={handleDelete}
            className="rounded-md p-1.5 text-muted-foreground transition-colors hover:bg-destructive/10 hover:text-destructive"
            title="删除"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Meta */}
      <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
        <span className="max-w-[200px] truncate">
          {authors.slice(0, 2).join(", ")}
          {authors.length > 2 && ` +${authors.length - 2}`}
        </span>
        {localPaper.published_at && (
          <span>· {new Date(localPaper.published_at).toLocaleDateString("zh-CN")}</span>
        )}
        <span className="flex items-center gap-0.5">
          <Eye className="h-3 w-3" />
          {localPaper.view_count || 0}
        </span>
      </div>

      {/* Categories */}
      {categories.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {categories.slice(0, 4).map((cat) => (
            <span
              key={cat}
              className="rounded-full bg-secondary px-2 py-0.5 text-[10px] text-secondary-foreground"
            >
              {cat}
            </span>
          ))}
        </div>
      )}

      {/* Abstract */}
      {abstract && (
        <p className="text-xs leading-relaxed text-muted-foreground">
          {isExpanded ? abstract : `${abstract.slice(0, 180)}${abstract.length > 180 ? "..." : ""}`}
          {abstract.length > 180 && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                setIsExpanded(!isExpanded);
              }}
              className="ml-1 text-primary hover:underline"
            >
              {isExpanded ? "收起" : "展开"}
            </button>
          )}
        </p>
      )}

      {/* Actions */}
      <div className="mt-auto flex items-center gap-2 pt-1">
        <button
          onClick={() => onSelect?.(localPaper)}
          className="flex items-center gap-1 rounded-md bg-primary/8 px-2.5 py-1.5 text-xs font-medium text-primary transition-colors hover:bg-primary/15"
        >
          <MessageSquare className="h-3 w-3" />
          阅读 / 问答
        </button>
        {localPaper.source_url && (
          <a
            href={localPaper.source_url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="flex items-center gap-1 rounded-md border border-border/60 px-2.5 py-1.5 text-xs text-muted-foreground transition-colors hover:bg-accent"
          >
            <ExternalLink className="h-3 w-3" />
            arXiv
          </a>
        )}
      </div>
    </div>
  );
}
