"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, GitMerge, RefreshCw,
  FileText, FolderOpen, Layers, Menu, X,
} from "lucide-react";
import { cn } from "@/lib/utils";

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
      {/* Brand header — Axiom Studia style */}
      <div className="px-4 py-4 border-b border-[#123E78]/45 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3" onClick={() => setMobileOpen(false)}>
          <div className="w-8 h-8 rounded-lg bg-[#0A1120] border border-[#123E78] flex items-center justify-center shadow-[0_0_14px_rgba(22,119,255,0.28)]">
            <Layers size={16} className="text-[#42C8FF]" />
          </div>
          <div>
            <h1 className="text-xs font-mono font-bold text-[#F1F5F9] tracking-[0.16em] uppercase">
              UNIFILE
            </h1>
            <p className="text-[10px] font-mono text-[#7186A2] tracking-wider uppercase">
              Unity of Files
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

      {/* Tagline strip */}
      <div className="px-4 pt-4">
        <div className="px-3 py-2 rounded-lg bg-[#0A1120] border border-[#123E78]/45 flex items-center justify-between">
          <span className="text-[10px] font-mono tracking-[0.14em] text-[#8CA0BA] uppercase">
            ONE PLATFORM. EVERY FILE.
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-[#42C8FF] shadow-[0_0_8px_#42C8FF]" />
        </div>
      </div>

      {/* Navigation groups */}
      <nav className="flex-1 px-3 py-5 space-y-6 overflow-y-auto">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="flex items-center gap-2 text-[10px] font-mono font-semibold text-[#7186A2] uppercase tracking-[0.16em] px-3 mb-2.5">
              <span className="text-[#6366F1] text-[8px]">◆</span>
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
                        ? "text-[#F1F5F9] bg-[#0E1A32]/90 border border-[#6366F1]/55 shadow-[0_0_16px_rgba(99,102,241,0.18)]"
                        : "text-[#8CA0BA] border border-transparent hover:text-[#F1F5F9] hover:bg-[#0A1120]"
                    )}
                  >
                    <Icon size={16} className={active ? "text-[#42C8FF]" : "text-[#7186A2]"} />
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
          Aerone Carl P. Peñol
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
          <div className="w-7 h-7 rounded-lg bg-[#0A1120] border border-[#123E78] flex items-center justify-center">
            <Layers size={14} className="text-[#42C8FF]" />
          </div>
          <span className="text-xs font-mono font-bold text-[#F1F5F9] tracking-[0.16em] uppercase">
            UNIFILE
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

      {/* Desktop sidebar */}
      <aside className="hidden md:flex w-64 h-screen flex-col bg-[#080B12] border-r border-[#123E78]/45 flex-shrink-0">
        {navContent}
      </aside>
    </>
  );
}
