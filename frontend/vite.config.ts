import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

// The backend already allows http://localhost:5173 and http://127.0.0.1:5173 through CORS
// (see backend/app/config.py), so no dev proxy is needed. `strictPort` makes Vite fail loudly
// instead of silently moving to 5174, which the backend's CORS list would then reject.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    strictPort: true,
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
    css: false,
  },
});
