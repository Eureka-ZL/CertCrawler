/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{vue,js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                linear: {
                    bg: '#08090a',
                    panel: '#0f1011',
                    surface: '#191a1b',
                    hover: '#28282c',
                    text: {
                        main: '#f7f8f8',
                        secondary: '#d0d6e0',
                        dim: '#8a8f98',
                        muted: '#62666d'
                    },
                    brand: {
                        indigo: '#5e6ad2',
                        purple: '#7170ff',
                        hover: '#828fff'
                    }
                }
            },
            fontFamily: {
                sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', '"Noto Sans SC"', 'sans-serif'],
                mono: ['"Berkeley Mono"', 'ui-monospace', 'monospace']
            },
            borderRadius: {
                DEFAULT: '0.75rem', // 12px
                'sm': '0.5rem',
                'md': '0.75rem',
                'lg': '1rem',
                'xl': '1.5rem', // 24px - Bento style
                '2xl': '2rem',
            },
            maxWidth: {
                '9xl': '112rem',
            }
        },
    },
    plugins: [],
}
