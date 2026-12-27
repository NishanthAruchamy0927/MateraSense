/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        // Bundled locally via @fontsource (no CDN) so typography is identical offline.
        sans: ['"Source Sans 3 Variable"', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'Consolas', 'monospace'],
      },
      colors: {
        // Midnight navy surfaces with cool, high-contrast slate text.
        midnight: '#0b1524',
        ink: '#152336',
        slate: {
          50: '#f5f7fb', 100: '#e9eef5', 200: '#d6deea', 300: '#bac7d6', 400: '#94a5b8',
          500: '#697b90', 600: '#4c5f76', 700: '#34465d', 800: '#202f43', 900: '#111d2d', 950: '#091321',
        },
        // Restrained cyan-teal accent.
        sky: {
          50: '#e6f7fa', 100: '#c9eef3', 200: '#9de0e9', 300: '#66cbd9', 400: '#2bb2c4',
          500: '#0797aa', 600: '#087c91', 700: '#086578', 800: '#0a5262', 900: '#0c4250', 950: '#082c39',
        },
      },
    },
  },
  plugins: [],
}
