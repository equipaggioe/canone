import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

// sveltekit.md, «Accesibilidad»: the levels of WCAG that every page meets.
const wcagTags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

test('the first page has its title, and no accessibility or CSP violations', async ({ page }) => {
	const blocked: string[] = [];
	await page.exposeFunction('reportViolation', (text: string) => blocked.push(text));
	await page.addInitScript(() => {
		document.addEventListener('securitypolicyviolation', (event) => {
			Reflect.get(window, 'reportViolation')(`${event.violatedDirective} ${event.blockedURI}`);
		});
	});
	const errors: string[] = [];
	page.on('pageerror', (error) => errors.push(error.message));
	// Vite sends / to paths.base, where Caddy serves the piece.
	await page.goto('/', { waitUntil: 'networkidle' });
	await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
	const results = await new AxeBuilder({ page }).withTags(wcagTags).analyze();
	expect(results.violations).toEqual([]);
	expect(blocked, 'blocked by the CSP').toEqual([]);
	expect(errors, 'errors on the page').toEqual([]);
});
