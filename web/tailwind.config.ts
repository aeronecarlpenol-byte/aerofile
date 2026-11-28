import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          50:  "#e8f0fb",
          100: "#c5d7f4",
          200: "#9ebced",
          300: "#77a1e6",
          400: "#5b8de1",
          500: "#1677FF",
          600: "#125ecc",
          700: "#123E78",
          800: "#0E1A32",
          900: "#0A1120",
          950: "#05060A",
        },
        surface: {
          DEFAULT: "#05060A",
          sidebar: "#080B12",
          card:    "#0A1120",
          hover:   "#0E1A32",
          inner:   "#0D1729",
          input:   "#060913",
          border:  "#123E78",
        },
        axiom: {
          blue:    "#1677FF",
          cyan:    "#42C8FF",
          violet:  "#6366F1",
          navy:    "#123E78",
        },
      },
      backgroundImage: {
        "gradient-brand":
          "linear-gradient(135deg, #0A1120 0%, #123E78 55%, #1677FF 100%)",
        "gradient-card":
          "linear-gradient(160deg, #0A1120 0%, #080E1C 100%)",
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"],
      },
      animation: {
        "fade-in":    "fadeIn 0.25s cubic-bezier(0.16, 1, 0.3, 1)",
        "slide-up":   "slideUp 0.35s cubic-bezier(0.16, 1, 0.3, 1)",
        "pulse-soft": "pulseSoft 2s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.55" },
        },
      },
      boxShadow: {
        card:   "0 4px 16px rgba(0, 0, 0, 0.75), 0 2px 4px rgba(0, 0, 0, 0.5)",
        glow:   "0 0 18px rgba(22, 119, 255, 0.4), 0 0 32px rgba(18, 62, 120, 0.3)",
        "glow-cyan": "0 0 22px rgba(66, 200, 255, 0.45)",
      },
    },
  },
  plugins: [],
};

export default config;
