import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import type { LayoutLoad } from './$types';

// sveltekit.md, «Opciones de página»: the pages with a session depend on its data.
export const ssr = false;
export const prerender = false;

export const load: LayoutLoad = async ({ fetch, depends }) => {
	depends('app:verification');
	const api = apiFor(fetch);
	const [countries, own] = await Promise.all([
		loaded(api.GET('/api/verification-documents')),
		loaded(api.GET('/api/verifications/current'))
	]);
	const { latest, approved } = own;
	const editable = latest?.status === 'draft' || latest?.status === 'returned';
	return { countries, latest, approved, open: editable ? latest : null };
};
