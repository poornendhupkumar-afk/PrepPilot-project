import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("node_modules/@codemirror") || id.includes("node_modules/@uiw/react-codemirror") || id.includes("node_modules/@lezer")) {
            return "codemirror";
          }
          if (id.includes("node_modules/jspdf") || id.includes("node_modules/html2canvas") || id.includes("node_modules/canvg")) {
            return "pdf-export";
          }
          if (id.includes("node_modules/react-router") || id.includes("node_modules/react-dom") || id.includes("node_modules/react/")) {
            return "react-vendor";
          }
          return undefined;
        },
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:5000",
      "/generate": "http://127.0.0.1:5000",
      "/evaluate_text": "http://127.0.0.1:5000",
      "/evaluate_audio": "http://127.0.0.1:5000",
      "/evaluate_video": "http://127.0.0.1:5000",
      "/overall_feedback": "http://127.0.0.1:5000",
      "/generate_presenter_video": "http://127.0.0.1:5000",
      "/videos": "http://127.0.0.1:5000",
      "/static/models": "http://127.0.0.1:5000",
    },
  },
});
