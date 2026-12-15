import { defineConfig } from '@playwright/test';
import { settings } from './config/settings';

export default defineConfig({
  testDir: './tests/api',
  fullyParallel: true,
  forbidOnly: settings.isCI,
  reporter: [['line'], ['html', { open: 'never' }]],
  projects: [{ name: 'api', use: { baseURL: settings.baseURL } }],
});
