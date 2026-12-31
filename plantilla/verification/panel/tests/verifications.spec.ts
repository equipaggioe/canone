import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import type { components } from '../src/lib/api/schema.js';

type Schemas = components['schemas'];

// The path of the piece (sveltekit.md, «Entrega»).
const root = '/panel/verifications';
// sveltekit.md, «Accesibilidad»: the levels of WCAG that every page meets.
const wcagTags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const id = '37a2b3c4-d5e6-4f70-8a91-b2c3d4e5f602';
const accountId = '6c2a1f3d-9e8b-4a7c-8d5e-1b2c3d4e5f60';
const at = '2026-12-30T10:00:00Z';
const pixel = Buffer.from(
	'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
	'base64'
);

/** What the page asked of the fake API, and what the API answers from now on. */
interface Api {
	detail: Schemas['VerificationDetail'];
	decisions: Schemas['DecisionPut'][];
	read: string[];
	queries: string[];
}

function detail(): Schemas['VerificationDetail'] {
	return {
		id,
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
async function serve(page: Page): Promise<Api> {
	const api: Api = { detail: detail(), decisions: [], read: [], queries: [] };
	await page.route(/\/api\/verifications(\?|$)/, (route) => {
		const query = new URL(route.request().url()).searchParams;
		api.queries.push(query.toString());
		const last = query.has('pageToken');
		const items = query.get('status') === 'rejected' ? [] : [api.detail];
		return route.fulfill({ json: { items, nextPageToken: last || !items.length ? '' : 'next' } });
	});
	await page.route('**/api/verifications/**', (route) => {
		// /api/verifications/{id}/{part}/{file}
		const [, part, file] = new URL(route.request().url()).pathname.split('/').slice(3);
		if (part === undefined) return route.fulfill({ json: api.detail });
		if (part === 'photos') {
			api.read.push(file ?? '');
			return route.fulfill({ contentType: 'image/png', body: pixel });
		}
		api.decisions.push(route.request().postDataJSON());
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

test('the queue opens with what waits, and pages', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	await page.goto(root);
	await expect(page.getByRole('link', { name: 'Por revisar' })).toHaveAttribute(
		'aria-current',
		'page'
	);
	await check();
	await page.getByRole('link', { name: 'Siguientes' }).click();
	await expect(page.getByRole('link', { name: 'Volver al principio' })).toBeVisible();
	await page.getByRole('link', { name: 'Rechazada' }).click();
	await expect(page.getByText('No hay ninguna en este estado.')).toBeVisible();
	// The page asks ahead for the link under the pointer, so there may be others among them.
	expect(api.queries).toContain('status=submitted&pageToken=next');
	expect(api.queries.at(0)).toBe('status=submitted');
	expect(api.queries.at(-1)).toBe('status=rejected');
	await check();
});

test('a photo is asked for only when it is opened', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	await page.goto(`${root}/${id}`);
	await expect(page.getByRole('heading', { level: 3 })).toHaveText([
		'Cara',
		'Frente de la identificación',
		'Reverso de la identificación'
	]);
	expect(api.read).toEqual([]);
	await page.getByRole('button', { name: 'Ver la foto Cara' }).click();
	await expect(page.getByRole('img', { name: 'Cara' })).toBeVisible();
	expect(api.read).toEqual(['photo-face']);
	await page.getByRole('button', { name: 'Ampliar Cara' }).click();
	await check();
});

test('a photo that does not open says so', async ({ page }) => {
	await serve(page);
	await page.route('**/photos/photo-face', (route) => route.fulfill({ status: 404 }));
	await page.goto(`${root}/${id}`);
	await page.getByRole('button', { name: 'Ver la foto Cara' }).click();
	await expect(page.getByRole('alert')).toContainText('no se pudo abrir');
});

test('an approval says how it was checked, and goes back to the queue', async ({ page }) => {
	const api = await serve(page);
	await page.goto(`${root}/${id}`);
	await page.getByLabel('Aprobar').check();
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	expect(api.decisions).toEqual([]);
	await page.getByLabel('Con las fotos').check();
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(page).toHaveURL(new RegExp(`${root}$`));
	expect(api.decisions).toEqual([
		{ outcome: 'approved', submittedAt: at, method: 'photos', reason: null, photos: [] }
	]);
});

test('a return names the photos to repeat', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	await page.goto(`${root}/${id}`);
	await page.getByLabel('Pedir otra foto').check();
	await page.getByLabel('Motivo').fill('La foto está borrosa');
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(page.getByRole('alert')).toContainText('Elige al menos una foto');
	expect(api.decisions).toEqual([]);
	await check();
	await page.getByRole('checkbox', { name: 'Frente de la identificación' }).check();
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(page).toHaveURL(new RegExp(`${root}$`));
	expect(api.decisions).toMatchObject([{ outcome: 'returned', photos: ['id_front'] }]);
});

test('what another person decided first is shown, and the decision is not kept', async ({
	page
}) => {
	const api = await serve(page);
	await page.route('**/decision', (route) => {
		api.detail = { ...api.detail, status: 'rejected', reason: 'No es la misma cara' };
		return route.fulfill({ status: 409 });
	});
	await page.goto(`${root}/${id}`);
	await page.getByLabel('Aprobar').check();
	await page.getByLabel('Con las fotos').check();
	await page.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(page.getByRole('alert')).toContainText('tu decisión no se guardó');
	await expect(page.getByText('No es la misma cara')).toBeVisible();
	await expect(page.getByRole('button', { name: 'Guardar la decisión' })).toHaveCount(0);
});

test('one without its photos says that they were deleted', async ({ page }) => {
	const check = await watch(page);
	const api = await serve(page);
	api.detail = { ...api.detail, status: 'approved', method: 'in_person', photos: [] };
	await page.goto(`${root}/${id}`);
	await expect(page.getByText('Las fotos ya se borraron')).toBeVisible();
	await check();
});
