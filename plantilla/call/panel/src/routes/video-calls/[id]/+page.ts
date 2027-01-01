import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ fetch, params }) => {
	const api = apiFor(fetch);
	const path = { call_id: params.id };
	const call = await loaded(api.GET('/api/video-calls/{call_id}', { params: { path } }));
	if (call.reason !== 'verification' || !call.subjectId) return { call, verification: null };
	// What the call is about goes beside it: each reason of the product asks for its own.
	const subject = { verification_id: call.subjectId };
	const verification = await loaded(
		api.GET('/api/verifications/{verification_id}', { params: { path: subject } })
	);
	return { call, verification };
};
