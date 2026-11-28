// AeroFile — Official Logo Component
import { cn } from "@/lib/utils";

interface AerofileLogoProps {
  size?: number;
  className?: string;
}

export function AerofileLogo({ size = 32, className }: AerofileLogoProps) {
  return (
    <img
      src="/aerofile-logo.png"
      alt="AeroFile logo"
      width={size}
      height={size}
      style={{ width: size, height: size }}
      className={cn(
        "flex-shrink-0 rounded-lg object-cover border border-[#37333E]/60",
        className
      )}
    />
  );
}
