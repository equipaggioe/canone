import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import type { components } from '../src/lib/api/schema.js';

type Schemas = components['schemas'];

// The path of the piece (sveltekit.md, «Entrega»).
const subject = '0b0e6f4e-5a43-4c3b-9d2e-6f1f6f2b1a01';
const root = '/web/call/verification';
// sveltekit.md, «Accesibilidad»: the levels of WCAG that every page meets.
const wcagTags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

// Chromium shows a moving picture as its camera. Without a window it has nobody to ask for the
// permission, and the second argument gives it.
test.use({
	launchOptions: {
		args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']
	}
});

/** What the page asked of the fake API, and what the API answers from now on. */
interface Api {
	call: Schemas['OwnVideoCall'] | null;
	available: boolean;
	started: Schemas['VideoCallPut'][];
	sent: string[];
}

function own(changes: Partial<Schemas['OwnVideoCall']> = {}): Schemas['OwnVideoCall'] {
	return {
		id: '5d1f0c52-7c0e-4f0a-a2a7-3a1d1f0e9b07',
		reason: 'verification',
		subjectId: subject,
		status: 'waiting',
		createdAt: '2026-12-30T10:00:00Z',
		startedAt: null,
		endedAt: null,
		asked: null,
		...changes
	};
}

/** Answers as the server, so the pages run without it; the types come from the contract. */
async function serve(page: Page, call: Api['call'] = null, available = true): Promise<Api> {
	const api: Api = { call, available, started: [], sent: [] };
	await page.route('**/api/video-calls/**', async (route) => {
		// /api/video-calls/{id}/{part}/{photo}
		const [id, part, photo] = new URL(route.request().url()).pathname.split('/').slice(3);
		if (id === 'current') return route.fulfill({ json: { videoCall: api.call } });
		if (id === 'availability') return route.fulfill({ json: { available: api.available } });
		if (part === undefined) {
			if (api.call) return route.fulfill({ json: api.call });
			if (!api.available) return route.fulfill({ status: 409 });
			api.started.push(route.request().postDataJSON());
			api.call = own({ id });
			return route.fulfill({ status: 201, json: api.call });
		}
		if (part === 'key') {
			const url = 'wss://equipaggio.net/api/video-rooms/websocket';
			return route.fulfill({ json: { url, key: 'the-key' } });
		}
		if (part === 'photos' && api.call) {
			api.sent.push(photo ?? '');
			api.call.asked = null;
		}
		if (part === 'end') api.call = null;
		return route.fulfill({ status: 204 });
	});
	return api;
}

/** The room of Equipaggio, where nobody else comes in: whole.spec.ts of canone joins the two. */
async function room(page: Page): Promise<string[]> {
	const keys: string[] = [];
	await page.routeWebSocket('wss://equipaggio.net/**', (socket) => {
		const [, key] = socket.protocols();
		keys.push(key ?? '');
		socket.send(
			JSON.stringify({ type: 'ready', data: { peer: false, relayOnly: false, iceServers: [] } })
		);
	});
	return keys;
}

/** Fails with a violation of accessibility or of the CSP, or with an error of the page. */
async function watch(page: Page) {
	const wrong: string[] = [];
	await page.exposeFunction('reportViolation', (text: string) => wrong.push(text));
	await page.addInitScript(() => {
		document.addEventListener('securitypolicyviolation', (event) => {
			Reflect.get(window, 'reportViolation')(`${event.violatedDirective} ${event.blockedURI}`);
		});
	});
	page.on('pageerror', (error) => wrong.push(error.message));
	return async () => {
		const results = await new AxeBuilder({ page }).withTags(wcagTags).analyze();
		expect(results.violations).toEqual([]);
		expect(wrong).toEqual([]);
	};
}

test('nobody calls while nobody attends, and the page notices who comes', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page, null, false);
	await page.clock.install();
	await page.goto(`${root}/${subject}`);
	await expect(page.getByText('En este momento nadie puede atenderte')).toBeVisible();
	await expect(page.getByRole('button', { name: 'Llamar' })).toHaveCount(0);
	await check();
	api.available = true;
	await page.clock.fastForward('00:20');
	await expect(page.getByRole('button', { name: 'Llamar' })).toBeVisible();
	await check();
});

test('a person calls, waits and hangs up', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	const keys = await room(page);
	await page.goto(`${root}/${subject}`);
	await page.getByRole('button', { name: 'Llamar' }).click();
	await expect(page.getByRole('status')).toContainText('te van a atender en un momento');
	expect(api.started).toEqual([{ reason: 'verification', subjectId: subject }]);
	expect(keys).toEqual(['the-key']);
	await page.getByRole('button', { name: 'Silenciar mi micrófono' }).click();
	await expect(page.getByRole('button', { name: 'Activar mi micrófono' })).toBeVisible();
	await check();
	await page.getByRole('button', { name: 'Colgar' }).click();
	await expect(page.getByRole('status')).toHaveText('La llamada terminó.');
	expect(api.call).toBeNull();
	await expect(page.getByRole('link', { name: 'Volver' })).toHaveAttribute(
		'href',
		'/web/verification'
	);
	await check();
});

test('the last one that attended left just before the call', async ({ page }) => {
	const api = await serve(page);
	await room(page);
	await page.goto(`${root}/${subject}`);
	await expect(page.getByRole('button', { name: 'Llamar' })).toBeVisible();
	api.available = false;
	await page.getByRole('button', { name: 'Llamar' }).click();
	await expect(page.getByText('En este momento nadie puede atenderte')).toBeVisible();
});

test('the photo that the operator asks for is taken in the call', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page, own({ asked: 'id_back' }));
	await room(page);
	await page.goto(`${root}/${subject}`);
	await page.getByRole('button', { name: 'Volver a la llamada' }).click();
	await expect(page.getByRole('alert')).toHaveText(
		'Te piden otra foto: Reverso de la identificación'
	);
	await check();
	await page.getByRole('button', { name: 'Tomar la foto', exact: true }).click();
	await expect(page.getByLabel('Lo que ve la cámara')).toBeVisible();
	await page.getByRole('button', { name: 'Tomar la foto', exact: true }).click();
	await check();
	await page.getByRole('button', { name: 'Usar esta foto' }).click();
	await expect(page.getByLabel('Lo que ve la cámara')).toHaveCount(0);
	expect(api.sent).toEqual(['id_back']);
	// The camera is of the call again.
	await expect
		.poll(() =>
			page.getByLabel('Tu video').evaluate((video: HTMLVideoElement) => {
				const stream = video.srcObject as MediaStream;
				return stream.getVideoTracks().map((track) => track.readyState);
			})
		)
		.toEqual(['live']);
	await expect(page.getByRole('status')).toContainText('te van a atender');
});

test('the page says what to do without the camera, and tries again', async ({ page }) => {
	const check = await watch(page);
	await page.addInitScript(() => {
		const media = navigator.mediaDevices;
		const open = media.getUserMedia.bind(media);
		let failed = false;
		media.getUserMedia = (constraints) => {
			if (failed) return open(constraints);
			failed = true;
			return Promise.reject(new DOMException('', 'NotAllowedError'));
		};
	});
	const api = await serve(page);
	await room(page);
	await page.goto(`${root}/${subject}`);
	await page.getByRole('button', { name: 'Llamar' }).click();
	await expect(page.getByRole('status')).toContainText('están bloqueados');
	expect(api.started).toEqual([]);
	await expect(page.getByRole('link', { name: 'Volver' })).toBeVisible();
	await check();
	await page.getByRole('button', { name: 'Intentar de nuevo' }).click();
	await expect(page.getByRole('status')).toContainText('te van a atender');
});

test('an open call about something else goes first', async ({ page }) => {
	await serve(page, own({ subjectId: '9a7b1c1e-63d8-4f0c-8f5e-0a9f6b7c8d21' }));
	await page.goto(`${root}/${subject}`);
	await expect(page).toHaveURL(/9a7b1c1e-63d8-4f0c-8f5e-0a9f6b7c8d21$/);
	await expect(page.getByRole('button', { name: 'Volver a la llamada' })).toBeVisible();
});

test('a reason that the product does not have is not found', async ({ page }) => {
	await serve(page);
	await page.goto('/web/call/other');
	await expect(page.getByText('No se encontró lo que buscas.')).toBeVisible();
});
