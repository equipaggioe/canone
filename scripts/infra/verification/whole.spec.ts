import { expect, test, type Browser, type Page } from '@playwright/test';

// The person and the operator, each in its browser, on the server, the database, the pieces and
// the Caddyfile of plantilla/. Without `camera` and `microphone` in permissions, Caddy would deny
// them.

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

/** Sends the photos of a document to its review. */
async function submit(person: Page): Promise<void> {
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
}

/** Waits until the video of the other side moves: the two see each other. */
async function sees(page: Page): Promise<void> {
	await expect(page.getByText('En llamada', { exact: true })).toBeVisible({ timeout: 15_000 });
	const frames = () =>
		page
			.getByLabel('La otra persona')
			.evaluate((video: HTMLVideoElement) => video.getVideoPlaybackQuality().totalVideoFrames);
	const before = await frames();
	await expect.poll(frames, { timeout: 15_000 }).toBeGreaterThan(before + 5);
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

	await submit(person);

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

test('a person is verified in a video call', async ({ browser }) => {
	const person = await enter(browser, 'caller');
	const operator = await enter(browser, 'operator');
	await submit(person);

	// Nobody calls until somebody attends.
	await person.getByRole('link', { name: 'Ir a la videollamada' }).click();
	await expect(person.getByText('En este momento nadie puede atenderte')).toBeVisible();
	await operator.goto('/panel/video-calls');
	await operator.getByRole('button', { name: 'Empezar a atender' }).click();
	await expect(operator.getByText('Estás atendiendo')).toBeVisible();
	await person.reload();
	await person.getByRole('button', { name: 'Llamar' }).click();
	await expect(person.getByText('te van a atender en un momento')).toBeVisible();

	await operator.getByRole('link', { name: /^Abrir/ }).click({ timeout: 15_000 });
	await operator.getByRole('button', { name: 'Atender', exact: true }).click();
	await Promise.all([sees(person), sees(operator)]);

	// The photo of the call takes the place of the one that was sent. The operator sees the camera
	// that takes it: its size changes with the camera.
	await operator.getByRole('button', { name: 'Pedirla en la llamada Reverso' }).click();
	await expect(operator.getByText('Esperando la foto: Reverso')).toBeVisible();
	await expect(person.getByText('Te piden otra foto: Reverso')).toBeVisible();
	await person.getByRole('button', { name: 'Tomar la foto', exact: true }).click();
	await expect(person.getByLabel('Lo que ve la cámara')).toBeVisible();
	await sees(operator);
	await person.getByRole('button', { name: 'Tomar la foto', exact: true }).click();
	await person.getByRole('button', { name: 'Usar esta foto' }).click();
	await expect(operator.getByText('Llegó la foto: Reverso')).toBeVisible();
	const image = operator.getByRole('img', { name: 'Reverso de la identificación' });
	await expect
		.poll(() => image.evaluate((item: HTMLImageElement) => [item.naturalWidth, item.naturalHeight]))
		.toEqual([1620, 1080]);
	await expect(person.getByLabel('Lo que ve la cámara')).toHaveCount(0);
	await Promise.all([sees(person), sees(operator)]);

	// Each side comes back to the same call.
	await person.reload();
	await expect(operator.getByText('La persona no está en la llamada')).toBeVisible();
	await person.getByRole('button', { name: 'Volver a la llamada' }).click();
	await Promise.all([sees(person), sees(operator)]);
	await operator.reload();
	await operator.getByRole('button', { name: 'Atender', exact: true }).click();
	await Promise.all([sees(person), sees(operator)]);

	await operator.getByLabel('Aprobar').check();
	await expect(operator.getByLabel('Por videollamada')).toBeChecked();
	await operator.getByRole('button', { name: 'Guardar la decisión' }).click();
	await expect(operator.getByText('Aprobada')).toBeVisible();
	await operator.getByRole('button', { name: 'Colgar' }).click();
	await expect(person.getByText('La llamada terminó.')).toBeVisible();
	await person.getByRole('link', { name: 'Volver' }).click();
	await expect(person.getByText('Tu identidad está verificada')).toBeVisible();

	await operator.getByRole('link', { name: 'Volver a las videollamadas' }).click();
	await expect(operator.getByText('Nadie espera una llamada.')).toBeVisible();
});

test('the person does not see the queues', async ({ browser }) => {
	const person = await enter(browser, 'person');
	for (const page of ['verifications', 'video-calls']) {
		await person.goto(`/panel/${page}`);
		await expect(person.getByText('No tienes permiso para hacer esto.')).toBeVisible();
	}
});
