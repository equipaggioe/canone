import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	const { latest, countries } = await parent();
	if (latest === null) redirect(307, resolve('/verification/start'));
	const country = countries.find((item) => item.country === latest.country);
	const asked = country?.documents.find((item) => item.document === latest.document);
	return { latest, photos: asked?.photos ?? [] };
};
