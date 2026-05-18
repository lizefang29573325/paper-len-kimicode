"use client";

import * as React from "react";
import { Search, Filter, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

const ARXIV_CATEGORIES = [
  "cs.AI", "cs.LG", "cs.CL", "cs.CV", "cs.RO", "cs.DB", "cs.DC",
  "cs.GT", "cs.IR", "cs.MA", "cs.NE", "cs.OS", "cs.PL", "cs.SE",
  "stat.ML", "q-bio.QM", "physics.comp-ph",
];

interface PaperSearchProps {
  onSearch: (query: string, filters: { categories: string[]; mode: "all" | "liked" | "recent" | "bookmarked" }) => void;
  loading?: boolean;
}

export function PaperSearch({ onSearch, loading }: PaperSearchProps) {
  const [query, setQuery] = React.useState("");
  const [showFilters, setShowFilters] = React.useState(false);
  const [selectedCats, setSelectedCats] = React.useState<string[]>([]);
  const [mode, setMode] = React.useState<"all" | "liked" | "recent" | "bookmarked">("all");

  function apply() {
    onSearch(query, { categories: selectedCats, mode });
  }

  function clear() {
    setQuery("");
    setSelectedCats([]);
    setMode("all");
    onSearch("", { categories: [], mode: "all" });
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="搜索标题、作者、摘要..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && apply()}
            className="h-9 pl-8 text-sm"
          />
          {query && (
            <button
              onClick={() => setQuery("")}
              className="absolute right-2 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
        <Button
          variant="outline"
          size="sm"
          className={cn("h-9 gap-1.5 text-xs", showFilters && "border-primary text-primary")}
          onClick={() => setShowFilters(!showFilters)}
        >
          <Filter className="h-3.5 w-3.5" />
          筛选
          {(selectedCats.length > 0 || mode !== "all") && (
            <span className="rounded-full bg-primary px-1.5 py-0 text-[10px] text-primary-foreground">
              {selectedCats.length + (mode !== "all" ? 1 : 0)}
            </span>
          )}
        </Button>
        <Button size="sm" className="h-9 text-xs" onClick={apply} disabled={loading}>
          {loading ? "搜索中..." : "搜索"}
        </Button>
      </div>

      {showFilters && (
        <div className="rounded-lg border border-border/60 bg-card/50 p-3 space-y-3">
          {/* Mode filter */}
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: "all", label: "全部" },
              { id: "recent", label: "最近 7 天" },
              { id: "liked", label: "已喜欢" },
              { id: "bookmarked", label: "已收藏" },
            ].map((m) => (
              <button
                key={m.id}
                onClick={() => setMode(m.id as typeof mode)}
                className={cn(
                  "rounded-full px-3 py-1 text-xs transition-colors",
                  mode === m.id
                    ? "bg-primary text-primary-foreground"
                    : "bg-secondary text-secondary-foreground hover:bg-secondary/80"
                )}
              >
                {m.label}
              </button>
            ))}
          </div>

          {/* Category filter */}
          <div className="flex flex-wrap gap-1">
            {ARXIV_CATEGORIES.map((cat) => (
              <button
                key={cat}
                onClick={() =>
                  setSelectedCats((prev) =>
                    prev.includes(cat) ? prev.filter((c) => c !== cat) : [...prev, cat]
                  )
                }
                className={cn(
                  "rounded-full px-2 py-0.5 text-[10px] transition-colors",
                  selectedCats.includes(cat)
                    ? "bg-primary/15 text-primary ring-1 ring-primary/30"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                )}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="flex justify-end gap-2">
            <Button variant="ghost" size="sm" className="h-7 text-xs" onClick={clear}>
              清除全部
            </Button>
            <Button size="sm" className="h-7 text-xs" onClick={apply}>
              应用筛选
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
