"use client";

import * as React from "react";
import { Settings, Plus, X, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, UserPreferences } from "@/lib/api";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

const DEFAULT_CATEGORIES = [
  "cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.RO", "stat.ML",
];

export function SettingsPanel() {
  const [prefs, setPrefs] = React.useState<UserPreferences | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [newInterest, setNewInterest] = React.useState("");
  const [newCategory, setNewCategory] = React.useState("");

  async function load() {
    try {
      const data = await api.getUserPreferences();
      setPrefs(data);
    } catch {
      toast.error("加载设置失败");
    }
  }

  React.useEffect(() => {
    load();
  }, []);

  async function save(updates: Partial<{ interests: string[]; categories: string[] }>) {
    setLoading(true);
    try {
      const data = await api.updateUserPreferences(updates);
      setPrefs(data);
      toast.success("设置已保存");
    } catch {
      toast.error("保存失败");
    } finally {
      setLoading(false);
    }
  }

  const interests = prefs?.interests || [];
  const categories = prefs?.categories || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2 text-sm font-semibold">
        <Settings className="h-4 w-4" />
        用户偏好设置
      </div>

      {/* Interests */}
      <div className="space-y-2">
        <label className="text-xs font-medium text-muted-foreground">研究兴趣标签</label>
        <div className="flex flex-wrap gap-1.5">
          {interests.map((tag) => (
            <span
              key={tag}
              className="inline-flex items-center gap-1 rounded-full bg-primary/10 px-2.5 py-1 text-xs text-primary"
            >
              {tag}
              <button
                onClick={() => save({ interests: interests.filter((t) => t !== tag) })}
                className="rounded-full hover:bg-primary/20"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
        <div className="flex gap-2">
          <Input
            placeholder="添加兴趣标签（如：LLM、多模态、RAG）"
            value={newInterest}
            onChange={(e) => setNewInterest(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && newInterest.trim()) {
                save({ interests: [...interests, newInterest.trim()] });
                setNewInterest("");
              }
            }}
            className="h-8 text-xs"
          />
          <Button
            size="sm"
            className="h-8 px-2"
            onClick={() => {
              if (newInterest.trim()) {
                save({ interests: [...interests, newInterest.trim()] });
                setNewInterest("");
              }
            }}
          >
            <Plus className="h-3.5 w-3.5" />
          </Button>
        </div>
      </div>

      {/* Categories */}
      <div className="space-y-2">
        <label className="text-xs font-medium text-muted-foreground">关注领域（arXiv 分类）</label>
        <div className="flex flex-wrap gap-1.5">
          {categories.map((cat) => (
            <span
              key={cat}
              className="inline-flex items-center gap-1 rounded-full bg-secondary px-2.5 py-1 text-xs text-secondary-foreground"
            >
              {cat}
              <button
                onClick={() => save({ categories: categories.filter((c) => c !== cat) })}
                className="rounded-full hover:bg-secondary/80"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
        </div>
        <div className="flex gap-2">
          <Input
            placeholder="添加分类（如：cs.AI）"
            value={newCategory}
            onChange={(e) => setNewCategory(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && newCategory.trim()) {
                save({ categories: [...categories, newCategory.trim()] });
                setNewCategory("");
              }
            }}
            className="h-8 text-xs"
          />
          <Button
            size="sm"
            className="h-8 px-2"
            onClick={() => {
              if (newCategory.trim()) {
                save({ categories: [...categories, newCategory.trim()] });
                setNewCategory("");
              }
            }}
          >
            <Plus className="h-3.5 w-3.5" />
          </Button>
        </div>
        <div className="flex flex-wrap gap-1">
          {DEFAULT_CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => {
                if (!categories.includes(cat)) {
                  save({ categories: [...categories, cat] });
                }
              }}
              className="rounded-md border border-border/60 px-2 py-0.5 text-[10px] text-muted-foreground transition-colors hover:bg-accent"
            >
              + {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2 pt-2">
        <Button variant="outline" size="sm" className="h-8 gap-1 text-xs" onClick={load} disabled={loading}>
          <RefreshCw className={cn("h-3 w-3", loading && "animate-spin")} />
          刷新
        </Button>
      </div>
    </div>
  );
}
