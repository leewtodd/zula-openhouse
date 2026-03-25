/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        teal: {
          DEFAULT: '#023F39',
          light: '#E6F0EF',
          mid: '#035E55',
        },
        ink: {
          DEFAULT: '#0D1419',
          light: '#4A5568',
        },
        ivory: {
          DEFAULT: '#F9F3ED',
          dark: '#F0E8DF',
        },
        merlot: {
          DEFAULT: '#4C0220',
          light: '#FDF2F4',
        },
      },
      fontFamily: {
        display: ['"Outfit"', 'sans-serif'],
        body: ['"Inter"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
