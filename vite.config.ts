import { defineConfig } from 'vitest/config';

export default defineConfig({
  base: './',
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 900,
    rollupOptions: { input: { main: 'index.html', demo: 'demo.html' } },
  },
  server: { port: 5173 },
  test: { include: ['tests/unit/**/*.test.ts'] },
});
