import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import { statuses } from '#lib/verification/states.js';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, url }) => {
	// A state the page does not have is the queue, which waits for a decision.
	const asked = url.searchParams.get('status');
	const status = statuses.find((item) => item === asked) ?? 'submitted';
	const pageToken = url.searchParams.get('pageToken') ?? undefined;
	const query = { status, pageToken };
	const page = await loaded(apiFor(fetch).GET('/api/verifications', { params: { query } }));
	return { status, page, first: pageToken === undefined };
};
