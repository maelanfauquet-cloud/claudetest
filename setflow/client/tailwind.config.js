/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        bg: {
          base: "#09090F",
          card: "#131320",
          hover: "#1A1A2E",
        },
        border: {
          DEFAULT: "#1E1E30",
          muted: "#141420",
        },
        text: {
          primary: "#E8E4DC",
          muted: "#8B8FA8",
        },
        accent: {
          DEFAULT: "#FF6B35",
          light: "#FFB347",
        },
        phase: {
          peak: "#FF6B35",
          build: "#9B7FD7",
          open: "#6B8ED7",
        },
      },
      fontFamily: {
        display: ['"Syne"', "ui-sans-serif", "system-ui"],
        body: ['"Inter"', "ui-sans-serif", "system-ui"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      borderRadius: {
        card: "16px",
        badge: "6px",
        input: "10px",
        btn: "10px",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        shimmer: {
          "0%": { backgroundPosition: "-200% 0" },
          "100%": { backgroundPosition: "200% 0" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.5s ease-out both",
        shimmer: "shimmer 1.6s linear infinite",
      },
    },
  },
  plugins: [],
};
