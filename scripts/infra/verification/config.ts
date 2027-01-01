import { defineConfig } from '@playwright/test';

export default defineConfig({
	testDir: '.',
	use: {
		baseURL: process.env.SITE,
		// Caddy signs its own certificate.
		ignoreHTTPSErrors: true,
		launchOptions: {
			args: [
				'--use-fake-device-for-media-stream',
				'--use-fake-ui-for-media-stream',
				`--use-file-for-fake-video-capture=${process.env.PICTURE}`,
				// The pages open the rooms at the address of Equipaggio, which their CSP allows.
				`--host-resolver-rules=MAP equipaggio.net:443 127.0.0.1:${process.env.ROOMS}`
			]
		}
	}
});
