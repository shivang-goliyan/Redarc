import type { Config } from 'tailwindcss'

export default {
  darkMode: 'class',
  content: [],
  theme: {
    extend: {
      colors: {
        primary: '#CCFF00',
        'bg-dark': '#0F0F0F',
        'industrial': '#1A1A1A',
        'terminal-gray': '#2a2a2a',
        'accent-blue': '#0066FF',
        'accent-mint': '#00FF99',
        'accent-crimson': '#FF0033',
        'accent-indigo': '#4F46E5',
      },
      fontFamily: {
        display: ['JetBrains Mono', 'monospace'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      borderRadius: {
        DEFAULT: '0px',
        sm: '0px',
        md: '0px',
        lg: '0px',
        xl: '0px',
        '2xl': '0px',
        '3xl': '0px',
        full: '9999px',
      },
    },
  },
} satisfies Config
