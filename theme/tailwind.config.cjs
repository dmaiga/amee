/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "../portals/templates/**/*.html",
    "../backoffice/templates/**/*.html",
    "../tickets/templates/**/*.html",
    "../messagerie/templates/**/*.html",
    "../quality_control/templates/**/*.html",
    "../theme/templates/**/*.html",
    "./static_src/js/**/*.js",   // classes écrites dans le JS (liste recherchable)
    "../backoffice/cms_contenus.py",   // couleurs des icônes de type, écrites dans le code
  ],
  // Échelle d'élévation de la charte : conservée même si un gabarit ne cite pas chaque niveau en toutes lettres.
  safelist: ["amee-elev-0", "amee-elev-1", "amee-elev-2", "amee-elev-3"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Public Sans", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [require("daisyui")],
  daisyui: {
    themes: [
      {
        amee: {
          "color-scheme": "light",
          primary: "#297F29",
          "primary-content": "#FFFFFF",
          secondary: "#174D3A",
          "secondary-content": "#FFFFFF",
          accent: "#B04A1E",
          "accent-content": "#FFFFFF",
          neutral: "#1C2923",
          "neutral-content": "#FFFFFF",
          "base-100": "#FFFFFF",
          "base-200": "#F7F8F4",
          "base-300": "#E5E9E6",
          "base-content": "#1C2923",
          info: "#2563EB",
          "info-content": "#FFFFFF",
          success: "#297F29",
          "success-content": "#FFFFFF",
          warning: "#A15C00",
          "warning-content": "#FFFFFF",
          error: "#B42318",
          "error-content": "#FFFFFF",
        },
      },
    ],
  },
};
