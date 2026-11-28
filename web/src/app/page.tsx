// UNIFILE — Dashboard Page
"use client";
import Link from "next/link";
import {
  GitMerge, RefreshCw, FileText, FolderOpen,
  ArrowRight, Zap, Shield, Layers,
} from "lucide-react";
import { Card, Badge } from "@/components/ui";

const TOOLS = [
  {
    href: "/merge",
    icon: GitMerge,
    title: "Universal Merge",
    description: "Combine PNG, JPG, PDF, DOCX, PPTX, TXT and more into a single PDF.",
    badge: "Core Feature",
    badgeColor: "purple" as const,
    gradient: "from-violet-600/20 to-purple-600/10",
    iconColor: "text-violet-400",
  },
  {
    href: "/convert",
    icon: RefreshCw,
    title: "Converter",
    description: "Convert files between formats: image to PDF, PDF to image, text to PDF.",
    badge: "Popular",
    badgeColor: "blue" as const,
    gradient: "from-blue-600/20 to-cyan-600/10",
    iconColor: "text-blue-400",
  },
  {
    href: "/pdf-tools",
    icon: FileText,
    title: "PDF Tools",
    description: "Rotate pages, delete pages, split, compress, and more.",
    badge: "PDF",
    badgeColor: "orange" as const,
    gradient: "from-orange-600/15 to-red-600/10",
    iconColor: "text-orange-400",
  },
  {
    href: "/files",
    icon: FolderOpen,
    title: "File Manager",
    description: "Manage your uploaded files, preview documents, and export results.",
    badge: "Manager",
    badgeColor: "green" as const,
    gradient: "from-emerald-600/15 to-teal-600/10",
    iconColor: "text-emerald-400",
  },
];

const FEATURES = [
  { icon: Zap,    text: "Real conversions — no extension renaming" },
  { icon: Shield, text: "Files deleted after 1 hour automatically" },
  { icon: Layers, text: "No account required, no login wall"       },
];

const FORMATS = ["PDF", "PNG", "JPG", "JPEG", "WEBP", "BMP", "TIFF", "GIF", "DOCX", "DOC", "PPTX", "PPT", "TXT", "RTF"];

export default function DashboardPage() {
  return (
    <div className="p-8 max-w-6xl mx-auto space-y-10 animate-fade-in">

      {/* Hero */}
      <section className="pt-4">
        <div className="mb-2">
          <Badge color="purple">v1.0</Badge>
        </div>
        <h1 className="text-5xl font-extrabold text-slate-100 leading-tight">
          <span className="gradient-text">UNIFILE</span>
        </h1>
        <p className="text-xl text-slate-400 mt-2 font-medium">
          ONE PLATFORM. <span className="text-violet-400">EVERY FILE.</span>
        </p>
        <p className="text-slate-500 text-sm mt-3 max-w-xl">
          Universal file management and conversion — merge, convert, rotate, split, compress.
          No account required. Created by{" "}
          <span className="text-slate-300 font-medium">Aerone Carl P. Peñol</span>.
        </p>

        {/* Quick feature list */}
        <div className="flex flex-wrap gap-4 mt-5">
          {FEATURES.map(({ icon: Icon, text }) => (
            <div key={text} className="flex items-center gap-2 text-sm text-slate-400">
              <Icon size={14} className="text-violet-400 flex-shrink-0" />
              <span>{text}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Tool Cards */}
      <section>
        <h2 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-4">Tools</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {TOOLS.map(({ href, icon: Icon, title, description, badge, badgeColor, gradient, iconColor }) => (
            <Link href={href} key={href} className="group">
              <Card className={`p-6 bg-gradient-to-br ${gradient} hover:scale-[1.01] hover:shadow-glow transition-all duration-200 cursor-pointer`}>
                <div className="flex items-start justify-between mb-4">
                  <div className="w-11 h-11 rounded-xl bg-surface border border-surface-border flex items-center justify-center">
                    <Icon size={22} className={iconColor} />
                  </div>
                  <Badge color={badgeColor}>{badge}</Badge>
                </div>
                <h3 className="font-bold text-slate-100 text-lg">{title}</h3>
                <p className="text-slate-400 text-sm mt-1 leading-relaxed">{description}</p>
                <div className="flex items-center gap-1 mt-4 text-xs font-medium text-slate-500 group-hover:text-violet-400 transition-colors">
                  Open tool <ArrowRight size={12} />
                </div>
              </Card>
            </Link>
          ))}
        </div>
      </section>

      {/* Supported Formats */}
      <section>
        <h2 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-4">Supported Formats</h2>
        <div className="flex flex-wrap gap-2">
          {FORMATS.map((fmt) => (
            <span
              key={fmt}
              className="text-xs font-mono bg-surface-card border border-surface-border text-slate-300 px-3 py-1 rounded-lg"
            >
              .{fmt.toLowerCase()}
            </span>
          ))}
        </div>
      </section>

      {/* CTA */}
      <section className="bg-gradient-brand rounded-2xl p-8 text-center shadow-glow">
        <h2 className="text-2xl font-bold text-white mb-2">Ready to merge your first files?</h2>
        <p className="text-violet-200 text-sm mb-6">Combine any file format into a single PDF in seconds.</p>
        <Link
          href="/merge"
          className="inline-flex items-center gap-2 bg-white text-violet-700 font-bold px-7 py-3 rounded-xl hover:bg-violet-50 transition-colors shadow-lg"
        >
          <GitMerge size={18} />
          Open Merge Studio
        </Link>
      </section>
    </div>
  );
}
