/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#3B82F6',
          light: '#EFF6FF',
          dark: '#2563EB',
        },
        secondary: {
          DEFAULT: '#10B981',
          light: '#F0FDF4',
          dark: '#059669',
        },
        success: '#22C55E',
        background: {
          DEFAULT: '#FFFFFF',
          alt: '#F9FAFB',
          page: '#F3F4F6',
        },
        border: '#E5E7EB',
        text: {
          primary: '#111827',
          secondary: '#6B7280',
          placeholder: '#9CA3AF',
        },
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      borderRadius: {
        'sm': '6px',
        'DEFAULT': '8px',
        'lg': '12px',
      },
      spacing: {
        'page': '24px',
        'card': '20px',
        'gutter': '16px',
      },
    },
  },
  plugins: [],
}
