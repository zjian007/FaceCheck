/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Score zones from the proposal & wireframes
        zone: {
          green: "#16a34a",
          yellow: "#eab308",
          red: "#dc2626",
        },
      },
    },
  },
  plugins: [],
};
