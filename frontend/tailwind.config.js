/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        "tertiary": "#4edea3",
        "secondary-container": "#4f319c",
        "surface-dim": "#131313",
        "surface-container-high": "#2a2a2a",
        "on-secondary": "#381385",
        "surface-container-lowest": "#0e0e0e",
        "on-surface-variant": "#ccc3d8",
        "secondary": "#cebdff",
        "primary-container": "#7c3aed",
        "on-primary-container": "#ede0ff",
        "on-primary": "#3f008e",
        "background": "#000000",
        "on-surface": "#e5e2e1",
        "surface-container-low": "#1c1b1b",
        "primary": "#d2bbff",
        "surface-bright": "#3a3939",
        "surface-container": "#201f1f",
        "surface": "#131313",
        "outline": "#958da1",
        "on-background": "#e5e2e1",
        "surface-variant": "#353534"
      },
      fontFamily: {
        "display-lg": ["Geist", "sans-serif"],
        "body-lg": ["Geist", "sans-serif"],
        "headline-lg": ["Geist", "sans-serif"],
        "body-md": ["Geist", "sans-serif"],
        "label-md": ["JetBrains Mono", "monospace"],
        "code-sm": ["JetBrains Mono", "monospace"],
        "headline-md": ["Geist", "sans-serif"],
        "headline-lg-mobile": ["Geist", "sans-serif"]
      }
    },
  },
  plugins: [],
}

