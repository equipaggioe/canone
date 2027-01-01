import { error, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { apiFor } from '#lib/api/client.js';
import { loaded } from '#lib/api/load.js';
import type { components } from '#lib/api/schema.js';
import { REASONS } from '#lib/call/reasons.js';
import type { PageLoad } from './$types';

const reasons = Object.keys(REASONS) as components['schemas']['CallReason'][];

export const load: PageLoad = async ({ fetch, params }) => {
	const reason = reasons.find((item) => item === params.reason);
	if (reason === undefined) error(404);
	const api = apiFor(fetch);
	const [{ videoCall: call }, { available }] = await Promise.all([
		loaded(api.GET('/api/video-calls/current')),
		loaded(api.GET('/api/video-calls/availability', { params: { query: { reason } } }))
	]);
	const subject = params.subject ?? null;
	// An account has one call at a time: the one that did not end goes first.
	if (call && (call.reason !== reason || call.subjectId !== subject)) {
		const open = { reason: call.reason, subject: call.subjectId ?? undefined };
		redirect(307, resolve('/call/[reason]/[[subject]]', open));
	}
	return { reason, subject, current: call, available };
};
