import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import type { components } from '../src/lib/api/schema.js';

type Schemas = components['schemas'];

// The path of the piece (sveltekit.md, «Entrega»).
const root = '/panel/video-calls';
// sveltekit.md, «Accesibilidad»: the levels of WCAG that every page meets.
const wcagTags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const id = '5d1f0c52-7c0e-4f0a-a2a7-3a1d1f0e9b07';
const subject = '37a2b3c4-d5e6-4f70-8a91-b2c3d4e5f602';
const accountId = '6c2a1f3d-9e8b-4a7c-8d5e-1b2c3d4e5f60';
const at = '2026-12-30T10:00:00Z';
const pixel = Buffer.from(
	'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
	'base64'
);

// Chromium shows a moving picture as its camera. Without a window it has nobody to ask for the
// permission, and the second argument gives it.
test.use({
	launchOptions: {
		args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream']
	}
});

/** What the page asked of the fake API, and what the API answers from now on. */
interface Api {
	calls: Schemas['VideoCallView'][];
	detail: Schemas['VerificationDetail'];
	attendance: string[];
	taken: boolean;
	read: string[];
	decisions: Schemas['DecisionPut'][];
}

function waiting(): Schemas['VideoCallView'] {
	return {
		id,
		accountId,
		reason: 'verification',
		subjectId: subject,
		status: 'waiting',
		createdAt: at,
		attendedBy: null,
		startedAt: null,
		endedAt: null,
		asked: null,
		answeredAt: null
	};
}

function detail(): Schemas['VerificationDetail'] {
	return {
		id: subject,
		accountId,
		country: 'MX',
		document: 'national_id',
		status: 'submitted',
		submittedAt: at,
		decidedAt: null,
		expiresAt: null,
		notice: '2026-12',
		consentedAt: at,
		decidedBy: null,
		method: null,
		reason: null,
		photos: (['id_front', 'id_back', 'face'] as const).map((photo) => ({
			id: `photo-${photo}`,
			photo,
			refused: false,
			createdAt: at
		}))
	};
}

/** Answers as the server, so the pages run without it; the types come from the contract. */
async function serve(page: Page, calls: Api['calls'] = [waiting()]): Promise<Api> {
	const api: Api = {
		calls,
		detail: detail(),
		attendance: [],
		taken: false,
		read: [],
		decisions: []
	};
	await page.route(/\/api\/video-calls$/, (route) => route.fulfill({ json: api.calls }));
	await page.route('**/api/video-calls/**', (route) => {
		// /api/video-calls/{id}/{part}
		const [first, part] = new URL(route.request().url()).pathname.split('/').slice(3);
		const [call] = api.calls;
		if (first === 'attendance') {
			api.attendance.push(route.request().method());
			return route.fulfill({ status: 204 });
		}
		if (!call) return route.fulfill({ status: 404 });
		if (part === undefined) return route.fulfill({ json: call });
		if (part === 'attendance') {
			call.attendedBy = '00000000-0000-4000-8000-000000000001';
			if (api.taken) return route.fulfill({ status: 409 });
			const url = 'wss://equipaggio.net/api/video-rooms/websocket';
			return route.fulfill({ json: { url, key: 'the-key' } });
		}
		if (part === 'asked') {
			// The person sends it at once.
			const { photo } = route.request().postDataJSON();
			Object.assign(call, { asked: photo, answeredAt: at });
			api.detail = structuredClone(api.detail);
			for (const item of api.detail.photos) if (item.photo === photo) item.id = `new-${photo}`;
		}
		if (part === 'end') Object.assign(call, { status: 'ended', endedAt: at });
		return route.fulfill({ status: 204 });
	});
	await page.route('**/api/verifications/**', (route) => {
		// /api/verifications/{id}/{part}/{file}
		const [, part, file] = new URL(route.request().url()).pathname.split('/').slice(3);
		if (part === undefined) return route.fulfill({ json: api.detail });
		if (part === 'files') {
			api.read.push(file ?? '');
			return route.fulfill({ contentType: 'image/png', body: pixel });
		}
		api.decisions.push(route.request().postDataJSON());
		api.detail = { ...api.detail, status: 'approved', method: 'video_call', decidedAt: at };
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

test('whoever attends says so each minute, and sees who comes', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page, []);
	await page.clock.install();
	await page.goto(root);
	await expect(page.getByText('Nadie espera una llamada.')).toBeVisible();
	await check();
	await page.getByRole('button', { name: 'Empezar a atender' }).click();
	await expect(page.getByText('Estás atendiendo')).toBeVisible();
	expect(api.attendance).toEqual(['PUT']);
	api.calls = [waiting()];
	await page.clock.runFor('01:00');
	await expect(page.getByRole('link', { name: `Abrir ${accountId}` })).toBeVisible();
	await expect(page).toHaveTitle('(1) Videollamadas');
	expect(api.attendance).toEqual(['PUT', 'PUT']);
	await check();
	await page.getByRole('button', { name: 'Dejar de atender' }).click();
	await expect(page.getByText('No estás atendiendo')).toBeVisible();
	expect(api.attendance).toEqual(['PUT', 'PUT', 'DELETE']);
});

test('attending goes on in another page of the panel, and ends with the tab', async ({ page }) => {
	const api = await serve(page);
	await page.goto(root);
	await page.getByRole('button', { name: 'Empezar a atender' }).click();
	await page.getByRole('link', { name: 'Abrir' }).click();
	await page.getByRole('link', { name: 'Volver a las videollamadas' }).click();
	await expect(page.getByText('Estás atendiendo')).toBeVisible();
	expect(api.attendance).toEqual(['PUT']);
	// The request outlives a page that closes, but not the routes of its test.
	await page.evaluate(() => window.dispatchEvent(new Event('pagehide')));
	await expect.poll(() => api.attendance).toEqual(['PUT', 'DELETE']);
});

test('an operator attends, asks for a photo, approves and hangs up', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	const keys = await room(page);
	await page.goto(`${root}/${id}`);
	// Before the call there is nobody to ask.
	await expect(page.getByRole('button', { name: 'Pedirla en la llamada' })).toHaveCount(0);
	await check();
	await page.getByRole('button', { name: 'Atender', exact: true }).click();
	await expect(page.getByRole('status')).toContainText('no está en la llamada');
	expect(keys).toEqual(['the-key']);
	await page.getByRole('button', { name: 'Pedirla en la llamada Reverso' }).click();
	await expect(page.getByText('Llegó la foto: Reverso de la identificación')).toBeVisible();
	// The one that came opens by itself, and no other.
	await expect(page.getByRole('img', { name: 'Reverso de la identificación' })).toBeVisible();
	expect(api.read).toEqual(['new-id_back']);
	await check();
	await page.getByLabel('Aprobar').check();
	await expect(page.getByLabel('Por videollamada')).toBeChecked();
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(page.getByText('Aprobada')).toBeVisible();
	expect(api.decisions).toMatchObject([{ outcome: 'approved', method: 'video_call' }]);
	// The call goes on, to say goodbye.
	await page.getByRole('button', { name: 'Colgar' }).click();
	await expect(page.getByText('La llamada terminó.')).toBeVisible();
	await expect(page.getByRole('link', { name: 'Volver a las videollamadas' })).toBeVisible();
	await check();
});

test('a call that another person attends says so', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	api.taken = true;
	await page.goto(`${root}/${id}`);
	await page.getByRole('button', { name: 'Atender', exact: true }).click();
	await expect(page.getByRole('alert')).toHaveText(
		'Otra persona del equipo atiende esta llamada.'
	);
	await check();
});

test('a call that ended is not attended', async ({ page }) => {
	await serve(page, [{ ...waiting(), status: 'ended', endedAt: at }]);
	await page.goto(`${root}/${id}`);
	await expect(page.getByText('La llamada terminó.')).toBeVisible();
	await expect(page.getByRole('button', { name: 'Atender', exact: true })).toHaveCount(0);
});
