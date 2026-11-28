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
          500: "#B9A0E6",
          600: "#125ecc",
          700: "#37333E",
          800: "#1B191F",
          900: "#111113",
          950: "#080809",
        },
        surface: {
          DEFAULT: "#080809",
          sidebar: "#0C0C0E",
          card:    "#111113",
          hover:   "#1B191F",
          inner:   "#19181C",
          input:   "#09090B",
          border:  "#37333E",
        },
        axiom: {
          blue:    "#B9A0E6",
          cyan:    "#D3BEF5",
          violet:  "#6366F1",
          navy:    "#37333E",
        },
      },
      backgroundImage: {
        "gradient-brand":
          "linear-gradient(135deg, #111113 0%, #37333E 55%, #B9A0E6 100%)",
        "gradient-card":
          "linear-gradient(160deg, #111113 0%, #080E1C 100%)",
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
        glow:   "0 0 18px rgba(185, 160, 230, 0.4), 0 0 32px rgba(55, 51, 62, 0.3)",
        "glow-cyan": "0 0 22px rgba(211, 190, 245, 0.45)",
      },
    },
  },
  plugins: [],
};

export default config;
