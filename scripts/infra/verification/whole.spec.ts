import { expect, test, type Browser, type Page } from '@playwright/test';

// The person and the operator, each in its browser, on the server, the database, the pieces and
// the Caddyfile of plantilla/. Without `camera` in permissions, Caddy would deny the camera.

const tokens: Record<string, string> = JSON.parse(process.env.TOKENS ?? '');

/** Opens a browser with the session of someone. */
async function enter(browser: Browser, name: string): Promise<Page> {
	const context = await browser.newContext();
	const value = tokens[name] ?? '';
	const cookie = { name: '__Host-session', value, path: '/', secure: true, httpOnly: true };
	await context.addCookies([
		{ ...cookie, domain: 'localhost', sameSite: 'Strict' as const }
	]);
	return context.newPage();
}

async function take(page: Page, title: string): Promise<void> {
	await expect(page.getByRole('heading', { level: 1 })).toHaveText(title);
	await page.getByRole('button', { name: 'Tomar la foto' }).click();
	await page.getByRole('button', { name: 'Usar esta foto' }).click();
	// The next photo, or the list, comes once the server kept this one.
	await expect(page.getByRole('heading', { level: 1 })).not.toHaveText(title);
}

/** Opens a photo in the panel; returns its size, and its color at some points across it. */
async function look(page: Page, name: string) {
	await page.getByRole('button', { name: `Ver la foto ${name}` }).click();
	const image = page.getByRole('img', { name });
	await expect.poll(() => image.evaluate((item: HTMLImageElement) => item.naturalWidth)).toBeGreaterThan(0);
	return image.evaluate((item: HTMLImageElement) => {
		const canvas = document.createElement('canvas');
		canvas.width = item.naturalWidth;
		canvas.height = item.naturalHeight;
		const context = canvas.getContext('2d');
		if (!context) throw new Error('No canvas');
		context.drawImage(item, 0, 0);
		const names = ['red', 'green', 'blue'];
		const color = (x: number) => {
			const [...found] = context.getImageData(canvas.width * x, canvas.height * 0.8, 1, 1).data;
			return names[found.slice(0, 3).indexOf(Math.max(...found.slice(0, 3)))];
		};
		return { width: canvas.width, height: canvas.height, left: color(0.3), right: color(0.7) };
	});
}

test('a person is verified, after repeating a photo', async ({ browser }) => {
	const person = await enter(browser, 'person');
	const operator = await enter(browser, 'operator');

	await person.goto('/web/verification');
	await person.getByLabel('Identificación oficial').check();
	await person.getByLabel('Acepto que usen').check();
	await person.getByRole('button', { name: 'Continuar' }).click();
	await person.getByRole('link', { name: 'Continuar' }).click();
	await take(person, 'Frente de la identificación');
	await take(person, 'Reverso de la identificación');
	await take(person, 'Cara');
	await person.getByRole('button', { name: 'Enviar a revisión' }).click();
	await expect(person.getByText('Estamos revisando tus fotos')).toBeVisible();

	await operator.goto('/panel/verifications');
	await operator.getByRole('link', { name: /^Revisar/ }).click();
	const front = await look(operator, 'Frente de la identificación');
	expect(front).toEqual({ width: 1620, height: 1080, left: 'red', right: 'blue' });
	const face = await look(operator, 'Cara');
	expect(face).toEqual({ width: 810, height: 1080, left: 'red', right: 'blue' });
	await operator.getByLabel('Pedir otra foto').check();
	await operator.getByRole('checkbox', { name: 'Reverso' }).check();
	await operator.getByLabel('Motivo').fill('El reverso está borroso');
	await operator.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(operator.getByText('Nadie espera una revisión.')).toBeVisible();

	await person.reload();
	await expect(person.getByText('El reverso está borroso')).toBeVisible();
	await person.getByRole('link', { name: 'Continuar' }).click();
	await take(person, 'Reverso de la identificación');
	await person.getByRole('button', { name: 'Enviar a revisión' }).click();
	await expect(person.getByText('Estamos revisando tus fotos')).toBeVisible();

	await operator.reload();
	await operator.getByRole('link', { name: /^Revisar/ }).click();
	await operator.getByLabel('Aprobar').check();
	await operator.getByLabel('Con las fotos').check();
	await operator.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(operator.getByText('Nadie espera una revisión.')).toBeVisible();

	await person.reload();
	await expect(person.getByText('Tu identidad está verificada')).toBeVisible();
});

test('the person does not see the queue', async ({ browser }) => {
	const person = await enter(browser, 'person');
	await person.goto('/panel/verifications');
	await expect(person.getByText('No tienes permiso para hacer esto.')).toBeVisible();
});
