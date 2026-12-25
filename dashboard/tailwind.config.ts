import type { Config } from "tailwindcss";

// brand design language — CH-021 dashboard visual overhaul.
// darkMode: 'class' so next-themes can toggle via `class="dark"` on <html>.
const config: Config = {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "ui-serif", "serif"],
      },
      colors: {
        // Semantic mode-flip tokens — paper=gold, live=crimson. Use these
        // in components that should re-skin when the bot flips to live mode.
        accent: "rgb(var(--accent) / <alpha-value>)",
        positive: "rgb(var(--positive) / <alpha-value>)",
        negative: "rgb(var(--negative) / <alpha-value>)",
        brand: {
          gold: {
            50: "rgb(var(--brand-gold-50) / <alpha-value>)",
            100: "rgb(var(--brand-gold-100) / <alpha-value>)",
            400: "rgb(var(--brand-gold-400) / <alpha-value>)",
            500: "rgb(var(--brand-gold-500) / <alpha-value>)",
            600: "rgb(var(--brand-gold-600) / <alpha-value>)",
            700: "rgb(var(--brand-gold-700) / <alpha-value>)",
          },
          black: "#0a0a0a",
        },
      },
      boxShadow: {
        gold: "0 4px 12px -2px rgba(212, 175, 55, 0.4)",
      },
    },
  },
  plugins: [],
};

export default config;
