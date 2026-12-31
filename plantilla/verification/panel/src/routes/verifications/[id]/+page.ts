import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params, depends }) => {
	depends('app:verification');
	const path = { verification_id: params.id };
	return {
		verification: await loaded(
			apiFor(fetch).GET('/api/verifications/{verification_id}', { params: { path } })
		)
	};
};
