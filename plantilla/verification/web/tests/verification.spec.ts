import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import type { components } from '../src/lib/api/schema.js';

type Schemas = components['schemas'];
type Own = Schemas['OwnVerification'];

// The path of the piece (sveltekit.md, «Entrega»).
const root = '/web/verification';
// sveltekit.md, «Accesibilidad»: the levels of WCAG that every page meets.
const wcagTags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const photos: Schemas['IdentityPhoto'][] = ['id_front', 'id_back', 'face'];
const at = '2026-12-30T10:00:00Z';

// Chromium shows a moving picture as its camera. Without a window it has nobody to ask for the
// permission, and the second argument gives it.
test.use({
	launchOptions: {
		args: ['--use-fake-device-for-media-stream=device-count=2', '--use-fake-ui-for-media-stream']
	}
});

/** What the page asked of the fake API, and what the API answers from now on. */
interface Api {
	own: Schemas['OwnVerifications'];
	started: Schemas['VerificationPut'][];
	sent: string[];
}

function verification(changes: Partial<Own> = {}): Own {
	return {
		id: '0b0e6f4e-5a43-4c3b-9d2e-6f1f6f2b1a01',
		country: 'MX',
		document: 'national_id',
		status: 'draft',
		reason: null,
		createdAt: at,
		submittedAt: null,
		decidedAt: null,
		expiresAt: null,
		missing: photos,
		...changes
	};
}

/** Answers as the server, so the pages run without it; the types come from the contract. */
async function serve(page: Page, latest: Own | null, approved: Own | null = null): Promise<Api> {
	const api: Api = { own: { latest, approved }, started: [], sent: [] };
	const documents: Schemas['CountryDocuments'][] = [
		{
			country: 'MX',
			documents: [
				{ document: 'national_id', photos },
				{ document: 'passport', photos: ['passport', 'face'] }
			]
		}
	];
	await page.route('**/api/verification-documents', (route) => route.fulfill({ json: documents }));
	await page.route('**/api/verifications/**', async (route) => {
		// /api/verifications/{id}/{part}/{photo}
		const [id, part, photo] = new URL(route.request().url()).pathname.split('/').slice(3);
		const now = api.own.latest;
		if (id === 'current') return route.fulfill({ json: api.own });
		if (part === undefined) {
			const body: Schemas['VerificationPut'] = route.request().postDataJSON();
			api.started.push(body);
			api.own.latest = verification({ id, document: body.document });
			return route.fulfill({ status: 201, json: api.own.latest });
		}
		if (now === null) return route.fulfill({ status: 404 });
		if (part === 'photos') {
			api.sent.push(photo ?? '');
			now.missing = now.missing.filter((item) => item !== photo);
		} else {
			now.status = 'submitted';
			now.submittedAt = at;
		}
		return route.fulfill({ status: 204 });
	});
	return api;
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

/** The size of the photo on screen, in its own pixels. */
function size(page: Page) {
	return page
		.getByRole('img', { name: 'La foto que tomaste' })
		.locator('canvas')
		.evaluate((canvas: HTMLCanvasElement) => canvas.width / canvas.height);
}

test('a person picks its document, takes each photo and sends them', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page, null);
	await page.goto(root);
	await expect(page.getByRole('heading', { level: 1 })).toHaveText('Elige tu documento');
	await page.getByLabel('Identificación oficial').check();
	await check();
	// Without the consent the browser does not send the form.
	await page.getByRole('button', { name: 'Continuar' }).click();
	expect(api.started).toEqual([]);
	await page.getByLabel('Acepto que usen').check();
	await page.getByRole('button', { name: 'Continuar' }).click();
	await expect(page.getByText('Falta', { exact: true })).toHaveCount(3);
	expect(api.started).toEqual([
		{ country: 'MX', document: 'national_id', notice: expect.any(String), consent: true }
	]);
	await check();

	await page.getByRole('link', { name: 'Continuar' }).click();
	for (const [title, ratio] of [
		['Frente de la identificación', 3 / 2],
		['Reverso de la identificación', 3 / 2],
		['Cara', 3 / 4]
	] as const) {
		await expect(page.getByRole('heading', { level: 1 })).toHaveText(title);
		await page.getByRole('button', { name: 'Tomar la foto' }).click();
		await check();
		expect(await size(page)).toBeCloseTo(ratio, 1);
		await page.getByRole('button', { name: 'Usar esta foto' }).click();
	}

	await page.getByRole('button', { name: 'Enviar a revisión' }).click();
	await expect(page.getByText('Estamos revisando tus fotos')).toBeVisible();
	expect(api.sent).toEqual(photos);
	await check();
});

test('a photo is taken again before it is sent', async ({ page }) => {
	const api = await serve(page, verification());
	await page.goto(`${root}/photos/id_front`);
	await page.getByRole('button', { name: 'Tomar la foto' }).click();
	await page.getByRole('button', { name: 'Repetir' }).click();
	await expect(page.getByRole('button', { name: 'Tomar la foto' })).toBeVisible();
	expect(api.sent).toEqual([]);
});

test('a returned one says why, and asks only for its photo', async ({ page }) => {
	const check = await watch(page);
	const reason = 'La foto está borrosa';
	await serve(page, verification({ status: 'returned', reason, missing: ['id_back'] }));
	await page.goto(root);
	await expect(page.getByText(reason)).toBeVisible();
	await expect(page.getByText('Falta', { exact: true })).toHaveCount(1);
	await expect(page.getByText('Lista', { exact: true })).toHaveCount(2);
	await check();
	await page.getByRole('link', { name: 'Continuar' }).click();
	await expect(page.getByRole('heading', { level: 1 })).toHaveText('Reverso de la identificación');
});

test('a photo that nobody asks for goes back to the list', async ({ page }) => {
	await serve(page, verification());
	await page.goto(`${root}/photos/passport`);
	await expect(page).toHaveURL(new RegExp(`${root}$`));
});

for (const [name, latest, approved, text] of [
	['approved', { status: 'approved' }, { status: 'approved' }, 'Tu identidad está verificada'],
	['expired', { status: 'approved' }, null, 'Tu verificación venció'],
	['rejected', { status: 'rejected', reason: 'No es la misma cara' }, null, 'No es la misma cara'],
	[
		'waiting, with one that holds',
		{ status: 'submitted' },
		{ status: 'approved' },
		'sigue valiendo'
	]
] as const) {
	test(`the page says that it is ${name}`, async ({ page }) => {
		const check = await watch(page);
		await serve(page, verification(latest), approved && verification(approved));
		await page.goto(root);
		await expect(page.getByText(text)).toBeVisible();
		await check();
	});
}

test('the camera turns off when the person leaves the page', async ({ page }) => {
	await page.addInitScript(() => {
		const media = navigator.mediaDevices;
		const open = media.getUserMedia.bind(media);
		media.getUserMedia = async (constraints) => {
			const stream = await open(constraints);
			Reflect.set(window, 'track', stream.getVideoTracks()[0]);
			return stream;
		};
	});
	await serve(page, verification());
	await page.goto(`${root}/photos/id_front`);
	await expect(page.getByRole('button', { name: 'Tomar la foto' })).toBeVisible();
	await page.getByRole('link', { name: 'Volver a la lista' }).click();
	await expect(page.getByRole('heading', { level: 1 })).toHaveText('Verifica tu identidad');
	expect(await page.evaluate(() => Reflect.get(window, 'track').readyState)).toBe('ended');
});

test('a document is taken with the camera that focuses', async ({ page }) => {
	// A phone with two cameras at its back, which gives first the one with a fixed focus.
	await page.addInitScript(() => {
		const facingMode = ['environment'];
		InputDeviceInfo.prototype.getCapabilities = function () {
			return this.kind === 'videoinput' ? { facingMode } : {};
		};
		let fixed: string | undefined;
		MediaStreamTrack.prototype.getCapabilities = function () {
			fixed ??= this.getSettings().deviceId;
			const focusMode = this.getSettings().deviceId === fixed ? ['manual'] : ['continuous'];
			return { facingMode, focusMode } as MediaTrackCapabilities;
		};
	});
	await serve(page, verification());
	await page.goto(`${root}/photos/id_front`);
	await expect(page.getByRole('button', { name: 'Tomar la foto' })).toBeVisible();
	const modes = await page.locator('video').evaluate((video: HTMLVideoElement) => {
		const [track] = (video.srcObject as MediaStream).getVideoTracks();
		return Reflect.get(track?.getCapabilities() ?? {}, 'focusMode');
	});
	expect(modes).toEqual(['continuous']);
});

for (const [error, text] of [
	['NotAllowedError', 'La cámara está bloqueada'],
	['NotFoundError', 'no tiene una cámara'],
	['NotReadableError', 'Otra aplicación']
] as const) {
	test(`the page says what to do with ${error}, and tries again`, async ({ page }) => {
		const check = await watch(page);
		await page.addInitScript((name) => {
			const media = navigator.mediaDevices;
			const open = media.getUserMedia.bind(media);
			let failed = false;
			media.getUserMedia = (constraints) => {
				if (failed) return open(constraints);
				failed = true;
				return Promise.reject(new DOMException('', name));
			};
		}, error);
		await serve(page, verification());
		await page.goto(`${root}/photos/id_front`);
		await expect(page.getByRole('alert')).toContainText(text);
		await check();
		await page.getByRole('button', { name: 'Intentar de nuevo' }).click();
		await expect(page.getByRole('button', { name: 'Tomar la foto' })).toBeVisible();
	});
}

test('a browser without a camera for pages says so', async ({ page }) => {
	await page.addInitScript(() => {
		Reflect.deleteProperty(Navigator.prototype, 'mediaDevices');
	});
	await serve(page, verification());
	await page.goto(`${root}/photos/id_front`);
	await expect(page.getByRole('alert')).toContainText('Este navegador no puede usar la cámara');
});

test('a photo the server refuses stays on screen, with its reason', async ({ page }) => {
	await serve(page, verification());
	await page.route('**/photos/id_front', (route) =>
		route.request().method() === 'PUT'
			? route.fulfill({ status: 429, json: {} })
			: route.fallback()
	);
	await page.goto(`${root}/photos/id_front`);
	await page.getByRole('button', { name: 'Tomar la foto' }).click();
	await page.getByRole('button', { name: 'Usar esta foto' }).click();
	await expect(page.getByRole('alert')).toContainText('demasiados intentos');
	await expect(page.getByRole('button', { name: 'Usar esta foto' })).toBeEnabled();
});
