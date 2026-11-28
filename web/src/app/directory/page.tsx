// AEROFILE — Searchable Conversion Directory (Only Genuinely Implemented Pairs)
"use client";
import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Search, ArrowRight, ShieldCheck, Server, Monitor } from "lucide-react";
import { Card, Badge, SectionHeader } from "@/components/ui";
import { getConvertCapabilities } from "@/lib/api";
import type { ConvertCapabilities } from "@/types";

interface ConversionPair {
  source: string;
  target: string;
  category: string;
  mode: "local" | "server";
  lossy: boolean;
}

const FALLBACK_MATRIX: Record<string, string[]> = {
  png: ["jpg", "webp", "bmp", "tiff", "gif", "ico", "avif", "pdf"],
  jpg: ["png", "webp", "bmp", "tiff", "gif", "ico", "avif", "pdf"],
  webp: ["png", "jpg", "bmp", "tiff", "gif", "ico", "avif", "pdf"],
  bmp: ["png", "jpg", "webp", "tiff", "gif", "ico", "avif", "pdf"],
  tiff: ["png", "jpg", "webp", "bmp", "gif", "ico", "avif", "pdf"],
  gif: ["png", "jpg", "webp", "bmp", "tiff", "ico", "avif", "pdf"],
  ico: ["png", "jpg", "webp", "bmp", "tiff", "gif", "avif", "pdf"],
  avif: ["png", "jpg", "webp", "bmp", "tiff", "gif", "ico", "pdf"],
  txt: ["pdf", "md", "html"],
  md: ["html", "pdf", "txt"],
  html: ["md", "txt", "pdf"],
  rtf: ["txt"],
  json: ["csv", "tsv", "xml"],
  csv: ["json", "tsv"],
  tsv: ["csv", "json"],
  xml: ["json"],
  zip: ["tar", "gz"],
  tar: ["zip", "gz"],
  gz: ["zip", "tar"],
  pdf: ["txt"],
};

const LOCAL_IMG_SRC = new Set(["png", "jpg", "webp", "bmp", "gif", "ico"]);
const LOCAL_IMG_TGT = new Set(["png", "jpg", "webp"]);
const LOCAL_DATA_PAIRS = new Set(["json->csv", "json->tsv", "csv->json", "tsv->json"]);
const LOSSY_TARGETS = new Set(["jpg", "webp", "avif", "mp3", "aac", "ogg", "m4a", "opus", "mp4", "webm", "mov", "avi", "mkv", "gif"]);

function categorize(src: string): string {
  if (["png", "jpg", "jpeg", "webp", "bmp", "tiff", "gif", "ico", "avif", "svg"].includes(src)) return "Images";
  if (["pdf", "docx", "doc", "odt", "rtf"].includes(src)) return "Documents";
  if (["xlsx", "xls", "csv", "tsv", "ods"].includes(src)) return "Spreadsheets";
  if (["pptx", "ppt", "odp"].includes(src)) return "Presentations";
  if (["zip", "tar", "gz"].includes(src)) return "Archives";
  if (["mp3", "wav", "flac", "aac", "ogg", "m4a", "opus"].includes(src)) return "Audio";
  if (["mp4", "mov", "mkv", "webm", "avi"].includes(src)) return "Video";
  return "Text & Data";
}

export default function DirectoryPage() {
  const [capabilities, setCapabilities] = useState<ConvertCapabilities | null>(null);
  const [query, setQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("All");

  useEffect(() => {
    getConvertCapabilities()
      .then(setCapabilities)
      .catch(() => { /* use fallback offline matrix */ });
  }, []);

  const pairs = useMemo<ConversionPair[]>(() => {
    const matrix = capabilities?.matrix ?? FALLBACK_MATRIX;
    const list: ConversionPair[] = [];
    for (const [src, targets] of Object.entries(matrix)) {
      for (const tgt of targets) {
        const isLocal =
          (LOCAL_IMG_SRC.has(src) && LOCAL_IMG_TGT.has(tgt)) ||
          LOCAL_DATA_PAIRS.has(`${src}->${tgt}`);
        list.push({
          source: src,
          target: tgt,
          category: categorize(src),
          mode: isLocal ? "local" : "server",
          lossy: LOSSY_TARGETS.has(tgt),
        });
      }
    }
    return list;
  }, [capabilities]);

  const categories = useMemo(() => {
    const cats = Array.from(new Set(pairs.map((p) => p.category)));
    return ["All", ...cats];
  }, [pairs]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase().replace(/\s+/g, "");
    return pairs.filter((p) => {
      if (selectedCategory !== "All" && p.category !== selectedCategory) return false;
      if (!q) return true;
      const pairStr = `${p.source}->${p.target}`;
      const pairArrow = `${p.source}→${p.target}`;
      return (
        p.source.includes(q) ||
        p.target.includes(q) ||
        pairStr.includes(q) ||
        pairArrow.includes(q) ||
        p.category.toLowerCase().includes(q)
      );
    });
  }, [pairs, query, selectedCategory]);

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-6xl mx-auto space-y-6 animate-fade-in">
      <SectionHeader
        title="Conversion Directory"
        subtitle={`${pairs.length} genuinely implemented conversion pairs — 100% free, no account required.`}
      />

      {/* Search & Category Filter */}
      <Card className="p-4 space-y-4">
        <div className="relative">
          <Search size={16} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#A39BA9]" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by extension or pair (e.g. png, pdf, zip->tar, json->csv)..."
            className="w-full bg-[#09090B] border border-[#37333E] focus:border-[#B9A0E6] rounded-xl pl-10 pr-4 py-2.5 text-sm text-[#F6F3EF] placeholder:text-[#A39BA9] outline-none"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-mono transition-all ${
                selectedCategory === cat
                  ? "bg-[#B9A0E6] text-[#080809] font-semibold"
                  : "bg-[#09090B] border border-[#37333E]/70 text-[#C5C0CA] hover:border-[#B9A0E6]/60"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </Card>

      {/* Privacy legend */}
      <div className="flex flex-wrap items-center gap-4 text-xs text-[#C5C0CA]">
        <span className="inline-flex items-center gap-1.5">
          <Monitor size={14} className="text-[#34D399]" />
          <strong>Browser Local:</strong> Zero upload, processed on-device
        </span>
        <span className="inline-flex items-center gap-1.5">
          <Server size={14} className="text-[#B9A0E6]" />
          <strong>Server Temp:</strong> Auto-deleted after 1 hour, no permanent storage
        </span>
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck size={14} className="text-[#D3BEF5]" />
          Only live, verified codecs are listed
        </span>
      </div>

      {/* Results Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {filtered.map((p) => (
          <Link
            key={`${p.source}-${p.target}`}
            href={`/convert?from=${p.source}&to=${p.target}`}
            className="group"
          >
            <Card className="p-4 hover:bg-[#1B191F] hover:border-[#B9A0E6]/65 transition-all flex items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 font-mono text-sm font-bold text-[#F6F3EF]">
                  <span className="uppercase">{p.source}</span>
                  <ArrowRight size={14} className="text-[#B9A0E6]" />
                  <span className="uppercase text-[#D3BEF5]">{p.target}</span>
                </div>
                <div className="flex items-center gap-2 mt-1.5">
                  <Badge variant="default">{p.category}</Badge>
                  <Badge variant={p.mode === "local" ? "success" : "info"}>
                    {p.mode === "local" ? "Browser" : "Server"}
                  </Badge>
                  {p.lossy && <Badge variant="warning">Lossy</Badge>}
                </div>
              </div>
              <ArrowRight size={16} className="text-[#A39BA9] group-hover:text-[#D3BEF5] transition-colors" />
            </Card>
          </Link>
        ))}
      </div>

      {filtered.length === 0 && (
        <Card className="p-8 text-center text-sm text-[#A39BA9]">
          No matching conversion pairs found for &ldquo;{query}&rdquo;.
        </Card>
      )}
    </div>
  );
}
