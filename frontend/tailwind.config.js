/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        lab: {
          bg: "#060913",
          surface: "#0C1324",
          card: "#111A30",
          border: "#1E2B47",
          blue: "#3B82F6",
          blueBright: "#60A5FA",
          orange: "#F97316",
          orangeBright: "#FB923C",
          ink: "#F1F5F9",
          muted: "#94A3B8",
        },
      },
      fontFamily: {
        display: ["Sora", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
    },
  },
  plugins: [],
};
