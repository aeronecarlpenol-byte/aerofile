// AEROFILE — Dashboard Page (Axiom Studia × Jujutsu Kaisen technical aesthetic)
"use client";
import Link from "next/link";
import {
  GitMerge, RefreshCw, FileText, FolderOpen,
  ArrowUpRight, Shield, Zap, Layers, Wrench, ScanText, Compass,
} from "lucide-react";
import { Card } from "@/components/ui";
import { AerofileLogo } from "@/components/ui/AerofileLogo";
import { BRAND } from "@/lib/brand";

const TOOLS = [
  {
    code: "01",
    kanji: "統",
    href: "/merge",
    icon: GitMerge,
    title: "UNIVERSAL MERGE",
    metric: "Multi-format",
    description: "Combine PNG, JPG, PDF, DOCX, PPTX, TXT into one PDF.",
    accent: "text-[#D3BEF5]",
  },
  {
    code: "02",
    kanji: "変",
    href: "/convert",
    icon: RefreshCw,
    title: "CONVERTER",
    metric: "PDF · PNG · JPG",
    description: "Convert images, text, and documents cleanly.",
    accent: "text-[#B9A0E6]",
  },
  {
    code: "03",
    kanji: "編",
    href: "/pdf-tools",
    icon: FileText,
    title: "PDF TOOLS",
    metric: "4 operations",
    description: "Rotate, delete pages, split, and compress PDFs.",
    accent: "text-[#A78BFA]",
  },
  {
    code: "04",
    kanji: "工",
    href: "/tools",
    icon: Wrench,
    title: "IMAGE & DATA",
    metric: "100% Local",
    description: "Compress, resize, crop, rotate images & format JSON/CSV/TSV/XML.",
    accent: "text-[#34D399]",
  },
  {
    code: "05",
    kanji: "読",
    href: "/ocr",
    icon: ScanText,
    title: "OCR EXTRACT",
    metric: "Tesseract.js",
    description: "Extract text from images locally in your browser.",
    accent: "text-[#D3BEF5]",
  },
  {
    code: "06",
    kanji: "覧",
    href: "/directory",
    icon: Compass,
    title: "DIRECTORY",
    metric: "Live Matrix",
    description: "Search all genuinely supported conversion pairs by extension.",
    accent: "text-[#B9A0E6]",
  },
  {
    code: "07",
    kanji: "管",
    href: "/files",
    icon: FolderOpen,
    title: "FILE MANAGER",
    metric: "1h session",
    description: "Inspect uploads, preview pages, and export outputs.",
    accent: "text-[#A78BFA]",
  },
];

const FORMATS = [
  "PDF", "PNG", "JPG", "WEBP", "AVIF", "ICO", "BMP",
  "TIFF", "GIF", "SVG", "DOCX", "TXT", "MD", "HTML", "RTF",
  "JSON", "CSV", "TSV", "XML", "ZIP", "TAR", "GZ",
];

export default function DashboardPage() {
  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-6xl mx-auto space-y-6 animate-fade-in">

      {/* Top Header Row — Axiom Studia style */}
      <header className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex items-start gap-3">
          <AerofileLogo size={38} className="mt-0.5 flex-shrink-0 drop-shadow-[0_0_16px_rgba(124,58,237,0.4)]" />
          <div className="min-w-0">
            <p className="text-[10px] sm:text-[11px] font-mono uppercase tracking-[0.16em] text-[#C5C0CA]">
              {BRAND.category}
            </p>
            <h1 className="text-2xl sm:text-4xl font-extrabold text-[#F6F3EF] tracking-tight mt-0.5">
              {BRAND.name}
            </h1>
            <p className="text-xs sm:text-sm text-[#C5C0CA] mt-1">
              {BRAND.tagline} • {BRAND.attribution}
            </p>
          </div>
        </div>

        {/* Right Telemetry Card */}
        <div className="bg-[#111113] border border-[#37333E]/65 rounded-xl px-4 py-3 text-left sm:text-right w-full sm:w-auto sm:min-w-[196px]">
          <p className="text-[11px] font-mono text-[#C5C0CA]">Engine v{BRAND.version}</p>
          <p className="text-lg font-mono font-bold text-[#F6F3EF] tracking-tight mt-0.5">
            22+ FORMATS
          </p>
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-[#D3BEF5] mt-0.5">
            ● FREE · PRIVACY-FIRST
          </p>
        </div>
      </header>

      {/* Main Feature Hero Panel — Axiom Studia × JJK Domain Expansion framing */}
      <section className="bg-[#111113] border border-[#37333E]/65 rounded-xl p-6 sm:p-8 relative overflow-hidden">
        <div
          className="pointer-events-none absolute -right-24 -top-24 w-72 h-72 rounded-full opacity-25 blur-3xl"
          style={{ background: "radial-gradient(circle, #7C3AED 0%, #B9A0E6 50%, transparent 75%)" }}
        />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-xl">
            <p className="text-[11px] font-mono uppercase tracking-[0.18em] text-[#A78BFA]">
              領域展開 · {BRAND.tagline}
            </p>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-[#F6F3EF] tracking-tight mt-2">
              {BRAND.tagline}
            </h2>
            <p className="text-sm text-[#C5C0CA] mt-2.5 leading-relaxed">
              {BRAND.description}
            </p>
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <a
                href="#tools"
                className="inline-flex items-center gap-2 bg-[#B9A0E6] hover:bg-[#D3BEF5] text-white font-semibold text-sm px-5 py-2.5 rounded-xl shadow-[0_0_18px_rgba(185,160,230,0.4)] hover:shadow-[0_0_24px_rgba(56,189,248,0.45)] transition-all"
              >
                Explore Tools
                <ArrowUpRight size={16} />
              </a>
              <Link
                href="/merge"
                className="inline-flex items-center gap-2 bg-[#09090B] border border-[#7C3AED]/60 hover:border-[#D3BEF5] text-[#F6F3EF] font-medium text-sm px-4 py-2.5 rounded-xl transition-all shadow-[0_0_14px_rgba(124,58,237,0.18)]"
              >
                Merge Files
              </Link>
            </div>
          </div>

          {/* Right highlights */}
          <div className="grid grid-cols-1 gap-2.5 lg:w-72">
            {[
              { icon: Zap,    label: "Real Processing",  desc: "PyMuPDF, pypdf, Pillow & LibreOffice" },
              { icon: Shield, label: "Magic-Byte Check", desc: "Validated uploads, 100 MB/file cap" },
              { icon: Layers, label: "Cross-Platform",   desc: "Web & Android on shared FastAPI" },
            ].map(({ icon: Icon, label, desc }) => (
              <div
                key={label}
                className="flex items-start gap-3 bg-[#09090B]/90 border border-[#37333E]/50 rounded-xl px-3.5 py-2.5"
              >
                <Icon size={15} className="text-[#D3BEF5] mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-semibold text-[#F6F3EF]">{label}</p>
                  <p className="text-[11px] text-[#A39BA9]">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
        <span className="pointer-events-none select-none absolute bottom-2.5 right-4 text-[10px] font-mono text-[#A39BA9]/60 tracking-widest">
          呪術廻戦 · 01
        </span>
      </section>

      {/* 4 Tool Cards — with JJK kanji watermarks */}
      <section id="tools" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {TOOLS.map(({ code, kanji, href, icon: Icon, title, metric, description, accent }) => (
          <Link href={href} key={href} className="group">
            <Card className="p-5 h-full hover:bg-[#1B191F] hover:border-[#7C3AED]/70 hover:shadow-[0_0_20px_rgba(124,58,237,0.22)] transition-all duration-150 relative overflow-hidden">
              <span className="absolute top-2 right-3.5 text-4xl font-bold text-[#37333E]/35 select-none pointer-events-none">
                {kanji}
              </span>
              <div className="flex items-center gap-2 mb-3">
                <Icon size={15} className={accent} />
                <span className="text-[11px] font-mono uppercase tracking-[0.14em] text-[#C5C0CA]">
                  {code} · {title}
                </span>
              </div>
              <p className="text-xl font-bold text-[#F6F3EF] tracking-tight">{metric}</p>
              <p className="text-xs text-[#A39BA9] mt-1.5 leading-relaxed">{description}</p>
            </Card>
          </Link>
        ))}
      </section>

      {/* Supported Formats & Brand Statement Strip */}
      <section className="bg-[#111113] border border-[#37333E]/55 rounded-xl px-5 py-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="text-[11px] font-mono uppercase tracking-[0.16em] text-[#C5C0CA]">
            SUPPORTED INPUTS
          </span>
          <div className="flex flex-wrap gap-1.5">
            {FORMATS.map((fmt) => (
              <span
                key={fmt}
                className="text-[11px] font-mono bg-[#09090B] border border-[#37333E]/60 text-[#C5C0CA] px-2.5 py-0.5 rounded-md"
              >
                .{fmt.toLowerCase()}
              </span>
            ))}
          </div>
        </div>
        <div className="pt-2 border-t border-[#37333E]/35 flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-[#A39BA9]">
          <span>{BRAND.name} — {BRAND.tagline}</span>
          <span>Built by Aerone. Designed to bring every format into one seamless experience.</span>
        </div>
      </section>
    </div>
  );
}
