"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, GitMerge, RefreshCw,
  FileText, FolderOpen, Layers, ChevronRight,
  Zap,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/",           icon: LayoutDashboard, label: "Dashboard"       },
  { href: "/merge",      icon: GitMerge,        label: "Merge Studio"    },
  { href: "/convert",    icon: RefreshCw,       label: "Converter"       },
  { href: "/pdf-tools",  icon: FileText,        label: "PDF Tools"       },
  { href: "/files",      icon: FolderOpen,      label: "File Manager"    },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-64 h-screen flex flex-col bg-surface-card border-r border-surface-border flex-shrink-0">
      {/* Brand */}
      <div className="px-5 py-6 border-b border-surface-border">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-violet-600 to-blue-600 flex items-center justify-center shadow-glow">
            <Layers size={18} className="text-white" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-100 tracking-wide">UNIFILE</h1>
            <p className="text-[10px] text-violet-400 font-medium tracking-widest uppercase">Unity of Files</p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <p className="text-[10px] text-slate-500 font-semibold uppercase tracking-widest px-3 mb-3">
          Tools
        </p>
        {NAV.map(({ href, icon: Icon, label }) => {
          const active = pathname === href || (href !== "/" && pathname.startsWith(href));
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-150",
                active
                  ? "text-slate-100 bg-gradient-to-r from-violet-600/25 to-blue-600/10 border border-violet-500/25"
                  : "text-slate-400 hover:text-slate-200 hover:bg-surface-hover"
              )}
            >
              <span className="flex items-center gap-3">
                <Icon size={16} className={active ? "text-violet-400" : ""} />
                {label}
              </span>
              {active && <ChevronRight size={14} className="text-violet-500" />}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="px-4 py-4 border-t border-surface-border">
        <div className="flex items-center gap-2 text-xs text-slate-500">
          <Zap size={12} className="text-violet-500" />
          <span>Creator: Aerone Carl P. Peñol</span>
        </div>
        <p className="text-[10px] text-slate-600 mt-1 pl-5">ONE PLATFORM. EVERY FILE.</p>
      </div>
    </aside>
  );
}
