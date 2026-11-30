/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: '#09090b',
        panel: 'rgba(24, 24, 27, 0.4)',
        border: 'rgba(255, 255, 255, 0.08)',
        primary: '#6366f1',
        textMain: '#f4f4f5',
        textMuted: '#a1a1aa',
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      boxShadow: {
        'glow': '0 0 20px -5px rgba(99, 102, 241, 0.3)',
      }
    },
  },
  plugins: [],
}