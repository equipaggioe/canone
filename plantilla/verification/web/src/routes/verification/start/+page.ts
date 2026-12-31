import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	// Another one waits for its decision: there is nothing to start.
	const { latest } = await parent();
	if (latest?.status === 'submitted') redirect(307, resolve('/verification'));
};
