import { defineConfig } from '@playwright/test';

export default defineConfig({
	testDir: 'tests',
	use: { baseURL: 'http://localhost:4173' },
	webServer: { command: 'pnpm build && pnpm exec vite preview', port: 4173 }
});
