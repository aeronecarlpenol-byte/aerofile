// UNIFILE — Reusable UI components
"use client";
import { cn } from "@/lib/utils";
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
  const base = "inline-flex items-center justify-center gap-2 font-semibold rounded-xl transition-all duration-200 select-none";
  const variants = {
    primary:   "bg-gradient-to-r from-violet-600 to-blue-600 hover:from-violet-500 hover:to-blue-500 text-white shadow-glow hover:scale-[1.02] active:scale-[0.98]",
    secondary: "bg-surface-card border border-surface-border hover:border-violet-500/50 text-slate-200 hover:bg-surface-hover",
    ghost:     "text-slate-400 hover:text-slate-200 hover:bg-surface-hover",
    danger:    "bg-red-600/90 hover:bg-red-500 text-white active:scale-[0.98]",
  };
  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-5 py-2.5 text-sm",
    lg: "px-7 py-3 text-base",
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

export function Badge({ children, color = "purple", className }: BadgeProps) {
  const colors = {
    purple: "bg-violet-500/15 text-violet-300 border-violet-500/25",
    blue:   "bg-blue-500/15 text-blue-300 border-blue-500/25",
    green:  "bg-emerald-500/15 text-emerald-300 border-emerald-500/25",
    orange: "bg-orange-500/15 text-orange-300 border-orange-500/25",
    red:    "bg-red-500/15 text-red-300 border-red-500/25",
    gray:   "bg-slate-500/15 text-slate-300 border-slate-500/25",
  };
  return (
    <span className={cn("inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border", colors[color], className)}>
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
      className={cn("bg-surface-card border border-surface-border rounded-2xl shadow-card", className)}
      {...props}
    >
      {children}
    </div>
  );
}

// ─── Progress Bar ──────────────────────────────────────────────────────────────

export function ProgressBar({ value, className }: { value: number; className?: string }) {
  return (
    <div className={cn("h-1.5 bg-surface-border rounded-full overflow-hidden", className)}>
      <div
        className="h-full rounded-full transition-all duration-300 ease-out"
        style={{
          width: `${Math.min(100, Math.max(0, value))}%`,
          background: "linear-gradient(90deg, #7c3aed, #3b82f6)",
        }}
      />
    </div>
  );
}

// ─── Spinner ───────────────────────────────────────────────────────────────────

export function Spinner({ size = 20, className }: { size?: number; className?: string }) {
  return <Loader2 size={size} className={cn("animate-spin text-violet-400", className)} />;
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
    <div className="flex flex-col items-center justify-center py-20 text-center gap-4">
      <div className="w-16 h-16 rounded-2xl bg-surface-card border border-surface-border flex items-center justify-center text-slate-500">
        {icon}
      </div>
      <div>
        <p className="text-slate-300 font-semibold">{title}</p>
        {description && <p className="text-slate-500 text-sm mt-1">{description}</p>}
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
    <div className="flex items-start justify-between mb-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-100">{title}</h2>
        {subtitle && <p className="text-sm text-slate-400 mt-1">{subtitle}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}
