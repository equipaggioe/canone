import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch }) => ({
	calls: await loaded(apiFor(fetch).GET('/api/video-calls'))
});
