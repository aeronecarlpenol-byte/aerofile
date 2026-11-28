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
          500: "#3f79db",
          600: "#2d5fab",
          700: "#1e3a5f",
          800: "#152843",
          900: "#0a1629",
          950: "#050c17",
        },
        surface: {
          DEFAULT: "#0f172a",
          card:    "#1e293b",
          hover:   "#273349",
          border:  "#2d3f5a",
        },
      },
      backgroundImage: {
        "gradient-brand":
          "linear-gradient(135deg, #1e3a5f 0%, #3730a3 50%, #7c3aed 100%)",
        "gradient-card":
          "linear-gradient(145deg, #1e293b 0%, #162032 100%)",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      animation: {
        "fade-in":    "fadeIn 0.3s ease-in-out",
        "slide-up":   "slideUp 0.4s ease-out",
        "pulse-soft": "pulseSoft 2s ease-in-out infinite",
        "spin-slow":  "spin 3s linear infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(16px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.6" },
        },
      },
      boxShadow: {
        card:   "0 4px 24px rgba(0, 0, 0, 0.4)",
        glow:   "0 0 20px rgba(124, 58, 237, 0.3)",
        "glow-blue": "0 0 20px rgba(59, 130, 246, 0.3)",
      },
    },
  },
  plugins: [],
};

export default config;
