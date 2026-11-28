// UNIFILE — Dashboard Page (Axiom Studia aesthetic)
"use client";
import Link from "next/link";
import {
  GitMerge, RefreshCw, FileText, FolderOpen,
  ArrowUpRight, Shield, Zap, Layers,
} from "lucide-react";
import { Card } from "@/components/ui";

const TOOLS = [
  {
    code: "01",
    href: "/merge",
    icon: GitMerge,
    title: "UNIVERSAL MERGE",
    metric: "Multi-format",
    description: "Combine PNG, JPG, PDF, DOCX, PPTX, TXT into one PDF.",
    accent: "text-[#42C8FF]",
  },
  {
    code: "02",
    href: "/convert",
    icon: RefreshCw,
    title: "CONVERTER",
    metric: "PDF · PNG · JPG",
    description: "Convert images, text, and documents cleanly.",
    accent: "text-[#1677FF]",
  },
  {
    code: "03",
    href: "/pdf-tools",
    icon: FileText,
    title: "PDF TOOLS",
    metric: "4 operations",
    description: "Rotate, delete pages, split, and compress PDFs.",
    accent: "text-[#A5B4FC]",
  },
  {
    code: "04",
    href: "/files",
    icon: FolderOpen,
    title: "FILE MANAGER",
    metric: "1h session",
    description: "Inspect uploads, preview pages, and export outputs.",
    accent: "text-[#34D399]",
  },
];

const FORMATS = [
  "PDF", "PNG", "JPG", "JPEG", "WEBP", "BMP",
  "TIFF", "GIF", "DOCX", "DOC", "PPTX", "PPT", "TXT", "RTF",
];

export default function DashboardPage() {
  return (
    <div className="p-6 sm:p-8 max-w-6xl mx-auto space-y-6 animate-fade-in">

      {/* Top Header Row — Axiom Studia style */}
      <header className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div>
          <p className="text-[11px] font-mono uppercase tracking-[0.18em] text-[#8CA0BA]">
            ONE PLATFORM · EVERY FILE
          </p>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-[#F1F5F9] tracking-tight mt-1">
            UNIFILE
          </h1>
          <p className="text-xs sm:text-sm text-[#8CA0BA] mt-1">
            Unity of Files • Shared FastAPI Engine • Created by Aerone Carl P. Peñol
          </p>
        </div>

        {/* Right Telemetry Card */}
        <div className="bg-[#0A1120] border border-[#123E78]/65 rounded-xl px-4 py-3 text-right min-w-[190px]">
          <p className="text-[11px] font-mono text-[#8CA0BA]">Universal Engine v1.0</p>
          <p className="text-lg font-mono font-bold text-[#F1F5F9] tracking-tight mt-0.5">
            14+ FORMATS
          </p>
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-[#42C8FF] mt-0.5">
            ● SYSTEM ACTIVE
          </p>
        </div>
      </header>

      {/* Main Feature Hero Panel — matching Axiom Studia "Lock in" card */}
      <section className="bg-[#0A1120] border border-[#123E78]/65 rounded-xl p-6 sm:p-8 relative overflow-hidden">
        <div
          className="pointer-events-none absolute -right-24 -top-24 w-72 h-72 rounded-full opacity-20 blur-3xl"
          style={{ background: "radial-gradient(circle, #1677FF, transparent 70%)" }}
        />
        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6">
          <div className="max-w-xl">
            <p className="text-[11px] font-mono uppercase tracking-[0.18em] text-[#8CA0BA]">
              UNIFIED WORKSPACE · NO LOGIN WALL
            </p>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-[#F1F5F9] tracking-tight mt-2">
              Merge &amp; Convert
            </h2>
            <p className="text-sm text-[#8CA0BA] mt-2 leading-relaxed">
              Combine documents, presentations, images, and text into one PDF—with real file
              conversion, page previews, rotation, splitting, and automatic 1-hour cleanup.
            </p>
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <Link
                href="/merge"
                className="inline-flex items-center gap-2 bg-[#1677FF] hover:bg-[#2B86FF] text-white font-semibold text-sm px-5 py-2.5 rounded-xl shadow-[0_0_18px_rgba(22,119,255,0.4)] hover:shadow-[0_0_24px_rgba(66,200,255,0.45)] transition-all"
              >
                Open Merge Studio
                <ArrowUpRight size={16} />
              </Link>
              <Link
                href="/convert"
                className="inline-flex items-center gap-2 bg-[#060913] border border-[#123E78] hover:border-[#1677FF] text-[#F1F5F9] font-medium text-sm px-4 py-2.5 rounded-xl transition-all"
              >
                Open Converter
              </Link>
            </div>
          </div>

          {/* Right highlights */}
          <div className="grid grid-cols-1 gap-2.5 lg:w-72">
            {[
              { icon: Zap,    label: "Real Processing", desc: "PyMuPDF, pypdf, Pillow & LibreOffice" },
              { icon: Shield, label: "Magic-Byte Check", desc: "Validated uploads, 100 MB/file cap" },
              { icon: Layers, label: "Cross-Platform",   desc: "Shared backend for Web & Android" },
            ].map(({ icon: Icon, label, desc }) => (
              <div
                key={label}
                className="flex items-start gap-3 bg-[#060913]/90 border border-[#123E78]/50 rounded-xl px-3.5 py-2.5"
              >
                <Icon size={15} className="text-[#42C8FF] mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-semibold text-[#F1F5F9]">{label}</p>
                  <p className="text-[11px] text-[#7186A2]">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 4 Tool Cards — matching Axiom Studia bottom 4 metric cards */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {TOOLS.map(({ code, href, icon: Icon, title, metric, description, accent }) => (
          <Link href={href} key={href} className="group">
            <Card className="p-5 h-full hover:bg-[#0E1A32] hover:border-[#1677FF]/80 hover:shadow-[0_0_20px_rgba(22,119,255,0.22)] transition-all duration-150 relative overflow-hidden">
              <span className="absolute top-3 right-4 text-2xl font-mono font-bold text-[#123E78]/45 select-none">
                {code}
              </span>
              <div className="flex items-center gap-2 mb-3">
                <Icon size={15} className={accent} />
                <span className="text-[11px] font-mono uppercase tracking-[0.14em] text-[#8CA0BA]">
                  {title}
                </span>
              </div>
              <p className="text-xl font-bold text-[#F1F5F9] tracking-tight">{metric}</p>
              <p className="text-xs text-[#7186A2] mt-1.5 leading-relaxed">{description}</p>
            </Card>
          </Link>
        ))}
      </section>

      {/* Supported Formats Strip */}
      <section className="bg-[#0A1120] border border-[#123E78]/55 rounded-xl px-5 py-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="text-[11px] font-mono uppercase tracking-[0.16em] text-[#8CA0BA]">
            SUPPORTED INPUTS
          </span>
          <div className="flex flex-wrap gap-1.5">
            {FORMATS.map((fmt) => (
              <span
                key={fmt}
                className="text-[11px] font-mono bg-[#060913] border border-[#123E78]/60 text-[#8CA0BA] px-2.5 py-0.5 rounded-md"
              >
                .{fmt.toLowerCase()}
              </span>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
