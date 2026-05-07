/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{vue,js}"],
  theme: {
    extend: {
      colors: {
        surface: {
          950: "#070a0f",
          900: "#0b1018",
          850: "#101720",
          800: "#141d29",
          700: "#202b3a",
        },
        line: "rgba(148, 163, 184, 0.16)",
        ink: "#e6edf7",
        muted: "#8b98aa",
        accent: "#78d4ff",
        mint: "#75e7b8",
        amber: "#f8c56a",
        danger: "#ff7b72",
      },
      borderRadius: {
        main: "16px",
      },
      boxShadow: {
        panel: "0 24px 80px rgba(0, 0, 0, 0.34)",
        lift: "0 22px 60px rgba(0, 0, 0, 0.42)",
        glow: "0 0 0 1px rgba(120, 212, 255, 0.14), 0 18px 60px rgba(120, 212, 255, 0.08)",
      },
    },
  },
  plugins: [],
};
