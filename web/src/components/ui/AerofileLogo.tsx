// AEROFILE — Official A+F Document Monogram Logo
import { cn } from "@/lib/utils";

interface AerofileLogoProps {
  size?: number;
  className?: string;
}

export function AerofileLogo({ size = 32, className }: AerofileLogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={cn("flex-shrink-0", className)}
      aria-label="AEROFILE logo"
    >
      <defs>
        <linearGradient id="aerofile-grad" x1="4" y1="4" x2="36" y2="36" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#7C3AED" />
          <stop offset="55%" stopColor="#B9A0E6" />
          <stop offset="100%" stopColor="#D3BEF5" />
        </linearGradient>
      </defs>
      {/* Folded document frame */}
      <path
        d="M10 4H24L32 12V32C32 34.2091 30.2091 36 28 36H10C7.79086 36 6 34.2091 6 32V8C6 5.79086 7.79086 4 10 4Z"
        fill="#111113"
        stroke="url(#aerofile-grad)"
        strokeWidth="2.2"
      />
      {/* Document corner fold */}
      <path
        d="M24 4V10C24 11.1046 24.8954 12 26 12H32"
        stroke="#D3BEF5"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      {/* Combined A + F geometric monogram */}
      <path
        d="M12.5 29L17.5 14H20L19 29M14.5 23.5H26.5M19.5 17.5H27.5"
        stroke="url(#aerofile-grad)"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
