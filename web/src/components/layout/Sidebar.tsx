"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, GitMerge, RefreshCw,
  FileText, FolderOpen, Menu, X,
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
    ],
  },
  {
    label: "STORAGE",
    items: [
      { href: "/files",     icon: FolderOpen, label: "File Manager" },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <>
      {/* Brand header — AEROFILE monogram + Axiom Studia framing */}
      <div className="px-4 py-4 border-b border-[#123E78]/45 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3" onClick={() => setMobileOpen(false)}>
          <AerofileLogo size={32} className="drop-shadow-[0_0_12px_rgba(124,58,237,0.35)]" />
          <div>
            <h1 className="text-xs font-mono font-bold text-[#F1F5F9] tracking-[0.16em] uppercase">
              {BRAND.name}
            </h1>
            <p className="text-[10px] font-mono text-[#7186A2] tracking-wide">
              {BRAND.tagline}
            </p>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="md:hidden p-1.5 rounded-lg text-[#8CA0BA] hover:text-[#F1F5F9] hover:bg-[#0E1A32]"
          aria-label="Close navigation"
        >
          <X size={16} />
        </button>
      </div>

      {/* Cursed-energy telemetry strip */}
      <div className="px-4 pt-4">
        <div className="px-3 py-2 rounded-lg bg-[#0A1120] border border-[#123E78]/45 flex items-center justify-between">
          <span className="text-[10px] font-mono tracking-[0.12em] text-[#8CA0BA] uppercase">
            領域展開 · WORKBENCH
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-[#38BDF8] shadow-[0_0_8px_#38BDF8]" />
        </div>
      </div>

      {/* Navigation groups */}
      <nav className="flex-1 px-3 py-5 space-y-6 overflow-y-auto">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="flex items-center gap-2 text-[10px] font-mono font-semibold text-[#7186A2] uppercase tracking-[0.16em] px-3 mb-2.5">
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
                        ? "text-[#F1F5F9] bg-[#0E1A32]/90 border border-[#7C3AED]/55 shadow-[0_0_16px_rgba(124,58,237,0.22)]"
                        : "text-[#8CA0BA] border border-transparent hover:text-[#F1F5F9] hover:bg-[#0A1120]"
                    )}
                  >
                    <Icon size={16} className={active ? "text-[#38BDF8]" : "text-[#7186A2]"} />
                    <span>{label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Footer */}
      <div className="px-4 py-3.5 border-t border-[#123E78]/45">
        <p className="text-[11px] font-mono text-[#8CA0BA]">
          {BRAND.attribution}
        </p>
        <p className="text-[10px] font-mono text-[#7186A2] mt-0.5 uppercase tracking-wider">
          No account · Auto-cleanup 1h
        </p>
      </div>
    </>
  );

  return (
    <>
      {/* Mobile header */}
      <div className="md:hidden flex items-center justify-between px-4 py-3 bg-[#080B12] border-b border-[#123E78]/45">
        <Link href="/" className="flex items-center gap-2.5">
          <AerofileLogo size={28} />
          <span className="text-xs font-mono font-bold text-[#F1F5F9] tracking-[0.16em] uppercase">
            {BRAND.name}
          </span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          className="p-2 rounded-lg bg-[#0A1120] border border-[#123E78]/60 text-[#F1F5F9]"
          aria-label="Open navigation"
        >
          <Menu size={16} />
        </button>
      </div>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="md:hidden fixed inset-0 z-50 flex">
          <div className="fixed inset-0 bg-black/75 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 h-full flex flex-col bg-[#080B12] border-r border-[#123E78]/50">
            {navContent}
          </aside>
        </div>
      )}

      {/* Mobile bottom navigation bar */}
      <nav
        aria-label="Mobile quick navigation"
        className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-[#080B12]/95 backdrop-blur-md border-t border-[#123E78]/60 px-2 py-1.5 flex items-center justify-around"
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
                  ? "text-[#42C8FF] bg-[#0E1A32]/90 border border-[#7C3AED]/50"
                  : "text-[#8CA0BA] hover:text-[#F1F5F9]"
              )}
            >
              <Icon size={17} />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-64 h-screen flex-col bg-[#080B12] border-r border-[#123E78]/45 flex-shrink-0">
        {navContent}
      </aside>
    </>
  );
}
