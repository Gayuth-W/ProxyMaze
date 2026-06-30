import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Surfaces — near-black base, progressively lighter panels.
        base: "#0a0a0a",
        surface: {
          DEFAULT: "#141414",
          card: "#191919",
          raised: "#1e1e1e",
          hover: "#222222",
        },
        line: {
          DEFAULT: "#262626",
          soft: "rgba(255,255,255,0.06)",
        },
        // Lime accent.
        accent: {
          DEFAULT: "#9dfe00",
          bright: "#b4ff3d",
          dim: "#86d900",
          soft: "rgba(157,254,0,0.12)",
        },
        ink: {
          DEFAULT: "#ffffff",
          muted: "#8b8b8b",
          faint: "#5f5f5f",
        },
        // Severity / status.
        critical: "#ff4d4f",
        high: "#ff8a3d",
        medium: "#fbbf24",
        low: "#60a5fa",
        ok: "#9dfe00",
        warn: "#fbbf24",
        danger: "#ff4d4f",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        xl: "14px",
        "2xl": "18px",
      },
      boxShadow: {
        card: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.6)",
        glow: "0 0 0 1px rgba(157,254,0,0.4), 0 0 24px -4px rgba(157,254,0,0.35)",
      },
      backgroundImage: {
        "accent-fade":
          "radial-gradient(120% 120% at 0% 0%, rgba(157,254,0,0.08) 0%, rgba(157,254,0,0) 55%)",
        "tile-fade": "linear-gradient(160deg, #232323 0%, #0c0c0c 100%)",
        "dot-grid":
          "radial-gradient(rgba(255,255,255,0.045) 1px, transparent 1px)",
      },
      keyframes: {
        "fade-in": {
          from: { opacity: "0", transform: "translateY(4px)" },
          to: { opacity: "1", transform: "translateY(0)" },
        },
        pulse_ring: {
          "0%": { boxShadow: "0 0 0 0 rgba(157,254,0,0.5)" },
          "70%": { boxShadow: "0 0 0 6px rgba(157,254,0,0)" },
          "100%": { boxShadow: "0 0 0 0 rgba(157,254,0,0)" },
        },
      },
      animation: {
        "fade-in": "fade-in 0.3s ease-out",
        "pulse-ring": "pulse_ring 2s infinite",
      },
    },
  },
  plugins: [],
};

export default config;
