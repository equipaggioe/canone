import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ params, parent }) => {
	const { open, countries } = await parent();
	const country = countries.find((item) => item.country === open?.country);
	const asked = country?.documents.find((item) => item.document === open?.document);
	const photo = asked?.photos.find((item) => item === params.photo);
	// It was sent, or the document does not ask for that photo.
	if (open === null || photo === undefined) redirect(307, resolve('/verification'));
	return { id: open.id, photo };
};
