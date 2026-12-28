import { defineConfig } from '@playwright/test';

/** Runs the finished build in the Chrome that is already installed. */
export default defineConfig({
  testDir: 'tests/e2e', timeout: 90_000, workers: 1, retries: 0, reporter: 'list',
  use: {
    baseURL: 'http://localhost:4173/', channel: 'chrome', trace: 'off', actionTimeout: 8_000,
    launchOptions: { args: ['--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist', '--force_high_performance_gpu', '--autoplay-policy=no-user-gesture-required'] },
  },
  webServer: { command: 'npx vite preview --port 4173 --strictPort', url: 'http://localhost:4173/', reuseExistingServer: true },
});
