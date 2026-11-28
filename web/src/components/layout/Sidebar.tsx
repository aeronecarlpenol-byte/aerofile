"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, GitMerge, RefreshCw,
  FileText, FolderOpen, Menu, X, Wrench, ScanText, Compass,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { BRAND } from "@/lib/brand";
import { AerofileLogo } from "@/components/ui/AerofileLogo";

const NAV_GROUPS = [
  {
    label: "OVERVIEW",
    items: [
      { href: "/", icon: LayoutDashboard, label: "Dashboard" },
    ],
  },
  {
    label: "DOCUMENT WORKBENCH",
    items: [
      { href: "/merge",     icon: GitMerge,   label: "Merge Studio" },
      { href: "/convert",   icon: RefreshCw,  label: "Converter"    },
      { href: "/pdf-tools", icon: FileText,   label: "PDF Tools"    },
      { href: "/tools",     icon: Wrench,     label: "Image & Data" },
      { href: "/ocr",       icon: ScanText,   label: "OCR Extract"  },
    ],
  },
  {
    label: "DISCOVERY & STORAGE",
    items: [
      { href: "/directory", icon: Compass,    label: "Format Directory" },
      { href: "/files",     icon: FolderOpen, label: "File Manager"     },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <>
      {/* Brand header — AEROFILE monogram + Axiom Studia framing */}
      <div className="px-4 py-4 border-b border-[#37333E]/45 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3" onClick={() => setMobileOpen(false)}>
          <AerofileLogo size={32} className="drop-shadow-[0_0_12px_rgba(124,58,237,0.35)]" />
          <div>
            <h1 className="text-xs font-mono font-bold text-[#F6F3EF] tracking-[0.16em] uppercase">
              {BRAND.name}
            </h1>
            <p className="text-[10px] font-mono text-[#A39BA9] tracking-wide">
              {BRAND.tagline}
            </p>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="md:hidden p-1.5 rounded-lg text-[#C5C0CA] hover:text-[#F6F3EF] hover:bg-[#1B191F]"
          aria-label="Close navigation"
        >
          <X size={16} />
        </button>
      </div>

      {/* Cursed-energy telemetry strip */}
      <div className="px-4 pt-4">
        <div className="px-3 py-2 rounded-lg bg-[#111113] border border-[#37333E]/45 flex items-center justify-between">
          <span className="text-[10px] font-mono tracking-[0.12em] text-[#C5C0CA] uppercase">
            領域展開 · WORKBENCH
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-[#D3BEF5] shadow-[0_0_8px_#D3BEF5]" />
        </div>
      </div>

      {/* Navigation groups */}
      <nav className="flex-1 px-3 py-5 space-y-6 overflow-y-auto">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="flex items-center gap-2 text-[10px] font-mono font-semibold text-[#A39BA9] uppercase tracking-[0.16em] px-3 mb-2.5">
              <span className="text-[#7C3AED] text-[8px]">◆</span>
              {group.label}
            </p>
            <div className="space-y-1">
              {group.items.map(({ href, icon: Icon, label }) => {
                const active = pathname === href || (href !== "/" && pathname.startsWith(href));
                return (
                  <Link
                    key={href}
                    href={href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150",
                      active
                        ? "text-[#F6F3EF] bg-[#1B191F]/90 border border-[#7C3AED]/55 shadow-[0_0_16px_rgba(124,58,237,0.22)]"
                        : "text-[#C5C0CA] border border-transparent hover:text-[#F6F3EF] hover:bg-[#111113]"
                    )}
                  >
                    <Icon size={16} className={active ? "text-[#D3BEF5]" : "text-[#A39BA9]"} />
                    <span>{label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-4 py-3.5 border-t border-[#37333E]/45">
        <p className="text-[11px] font-mono text-[#C5C0CA]">
          {BRAND.attribution}
        </p>
        <p className="text-[10px] font-mono text-[#A39BA9] mt-0.5 uppercase tracking-wider">
          No account · Auto-cleanup 1h
        </p>
      </div>
    </>
  );

  return (
    <>
      {/* Mobile header */}
      <div className="md:hidden flex items-center justify-between px-4 py-3 bg-[#0C0C0E] border-b border-[#37333E]/45">
        <Link href="/" className="flex items-center gap-2.5">
          <AerofileLogo size={28} />
          <span className="text-xs font-mono font-bold text-[#F6F3EF] tracking-[0.16em] uppercase">
            {BRAND.name}
          </span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg bg-[#111113] border border-[#37333E]/60 text-[#F6F3EF]"
          aria-label="Open navigation"
        >
          <Menu size={16} />
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div className="fixed inset-0 bg-black/75 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 h-full flex flex-col bg-[#0C0C0E] border-r border-[#37333E]/50">
            {navContent}
          </aside>
        </div>
      )}

      {/* Mobile bottom navigation bar */}
      <nav
        aria-label="Mobile quick navigation"
        className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-[#0C0C0E]/95 backdrop-blur-md border-t border-[#37333E]/60 px-2 py-1.5 flex items-center justify-around"
      >
        {[
          { href: "/", icon: LayoutDashboard, label: "Home" },
          { href: "/merge", icon: GitMerge, label: "Merge" },
          { href: "/convert", icon: RefreshCw, label: "Convert" },
          { href: "/pdf-tools", icon: FileText, label: "PDF" },
          { href: "/files", icon: FolderOpen, label: "Files" },
        ].map(({ href, icon: Icon, label }) => {
          const active = pathname === href || (href !== "/" && pathname.startsWith(href));
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex flex-col items-center justify-center gap-0.5 px-3 py-1.5 rounded-xl text-[10px] font-mono transition-colors min-w-[56px]",
                active
                  ? "text-[#D3BEF5] bg-[#1B191F]/90 border border-[#7C3AED]/50"
                  : "text-[#C5C0CA] hover:text-[#F6F3EF]"
              )}
            >
              <Icon size={17} />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-64 h-screen flex-col bg-[#0C0C0E] border-r border-[#37333E]/45 flex-shrink-0">
        {navContent}
      </aside>
    </>
  );
}
