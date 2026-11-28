// AEROFILE — Reusable UI components (Axiom Studia technical dark theme)
"use client";
import { cn } from "@/lib/utils";
import { BRAND } from "@/lib/brand";
import { Loader2 } from "lucide-react";

// ─── Button ────────────────────────────────────────────────────────────────────

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  icon?: React.ReactNode;
}

export function Button({
  children, variant = "primary", size = "md",
  loading, icon, className, disabled, ...props
}: ButtonProps) {
  const base = "inline-flex items-center justify-center gap-2 font-semibold rounded-xl transition-all duration-150 select-none";
  const variants = {
    primary:   "bg-[#1677FF] hover:bg-[#2B86FF] text-white shadow-[0_0_18px_rgba(22,119,255,0.4)] hover:shadow-[0_0_24px_rgba(66,200,255,0.45)] active:scale-[0.98]",
    secondary: "bg-[#0A1120] border border-[#123E78] hover:border-[#1677FF] text-[#F1F5F9] hover:bg-[#0E1A32]",
    ghost:     "text-[#8CA0BA] hover:text-[#F1F5F9] hover:bg-[#0E1A32]",
    danger:    "bg-[#DC2626] hover:bg-[#EF4444] text-white shadow-[0_0_14px_rgba(239,68,68,0.35)] active:scale-[0.98]",
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-5 py-2.5 text-sm",
    lg: "px-6 py-3 text-sm",
  };

  return (
    <button
      className={cn(base, variants[variant], sizes[size], disabled && "opacity-40 cursor-not-allowed", className)}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <Loader2 size={14} className="animate-spin" /> : icon}
      {children}
    </button>
  );
}

// ─── Badge ─────────────────────────────────────────────────────────────────────

interface BadgeProps {
  children: React.ReactNode;
  color?: "purple" | "blue" | "green" | "orange" | "red" | "gray";
  className?: string;
}

export function Badge({ children, color = "blue", className }: BadgeProps) {
  const colors = {
    purple: "bg-[#6366F1]/15 text-[#A5B4FC] border-[#6366F1]/35",
    blue:   "bg-[#123E78]/45 text-[#42C8FF] border-[#1677FF]/35",
    green:  "bg-[#10B981]/15 text-[#34D399] border-[#10B981]/30",
    orange: "bg-[#F59E0B]/15 text-[#FBBF24] border-[#F59E0B]/30",
    red:    "bg-[#EF4444]/15 text-[#F87171] border-[#EF4444]/30",
    gray:   "bg-[#0D1729] text-[#8CA0BA] border-[#123E78]/60",
  };
  return (
    <span className={cn("inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-mono font-medium border", colors[color], className)}>
      {children}
    </span>
  );
}

// ─── Card ──────────────────────────────────────────────────────────────────────

export function Card({
  children, className, ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn("bg-[#0A1120] border border-[#123E78]/60 rounded-xl shadow-card", className)}
      {...props}
    >
      {children}
    </div>
  );
}

// ─── Progress Bar ──────────────────────────────────────────────────────────────

export function ProgressBar({ value, className }: { value: number; className?: string }) {
  return (
    <div className={cn("h-1.5 bg-[#0D1729] rounded-full overflow-hidden", className)}>
      <div
        className="h-full rounded-full transition-all duration-300 ease-out"
        style={{
          width: `${Math.min(100, Math.max(0, value))}%`,
          background: "linear-gradient(90deg, #1677FF, #42C8FF)",
        }}
      />
    </div>
  );
}

// ─── Spinner ───────────────────────────────────────────────────────────────────

export function Spinner({ size = 20, className }: { size?: number; className?: string }) {
  return <Loader2 size={size} className={cn("animate-spin text-[#42C8FF]", className)} />;
}

// ─── Empty State ───────────────────────────────────────────────────────────────

export function EmptyState({
  icon, title, description, action,
}: {
  icon: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center gap-4 border border-dashed border-[#123E78]/55 rounded-xl bg-[#0A1120]/40">
      <div className="w-14 h-14 rounded-xl bg-[#0A1120] border border-[#123E78] flex items-center justify-center text-[#42C8FF]">
        {icon}
      </div>
      <div>
        <p className="text-[#F1F5F9] font-semibold">{title}</p>
        {description && <p className="text-[#8CA0BA] text-sm mt-1">{description}</p>}
      </div>
      {action}
    </div>
  );
}

// ─── Section Header ────────────────────────────────────────────────────────────

export function SectionHeader({
  title, subtitle, action,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex items-start justify-between gap-4 mb-6">
      <div>
        <p className="text-[11px] font-mono uppercase tracking-[0.16em] text-[#8CA0BA] mb-1">
          {BRAND.name} WORKBENCH
        </p>
        <h2 className="text-2xl sm:text-3xl font-extrabold text-[#F1F5F9] tracking-tight">{title}</h2>
        {subtitle && <p className="text-sm text-[#8CA0BA] mt-1">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}
