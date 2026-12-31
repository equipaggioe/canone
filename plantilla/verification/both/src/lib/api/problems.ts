import { m } from '#lib/paraglide/messages.js';
import { ApiError, NetworkError } from './client.js';

// transversal.md, «Errores»: the same domain in every environment.
const PROBLEMS = 'https://sample.example/api/problems/';

/** What the page says of an error, and the trace id it shows for a 5xx or an unknown type. */
export interface Failure {
	text: string;
	traceId?: string;
}

// The text of each problem type the pages meet, by its type.
const typeTexts: Record<string, () => string> = {
	[`${PROBLEMS}validation`]: m.error_validation,
	[`${PROBLEMS}image-rejected`]: m.error_image_rejected
};

// The text of each status of an about:blank problem, or of a type the page does not know.
const statusTexts: Record<number, () => string> = {
	400: m.error_bad_request,
	401: m.error_signed_out,
	403: m.error_forbidden,
	404: m.error_not_found,
	409: m.error_conflict,
	422: m.error_validation,
	429: m.error_too_many,
	500: m.error_server
};

function statusText(status: number): string {
	// An unknown status counts as the x00 of its class, and one out of range as a 5xx.
	const known = status >= 100 && status <= 599 ? status : 500;
	const text = statusTexts[known] ?? statusTexts[Math.floor(known / 100) * 100];
	if (text === undefined) throw new Error(`No text for the status ${status}`);
	return text();
}

/** Describes what failed: an answer of the API, or the network. Anything else is a bug. */
export function describe(caught: unknown): Failure {
	if (caught instanceof NetworkError) return { text: m.error_network() };
	if (!(caught instanceof ApiError)) throw caught;
	const typeText = typeTexts[caught.type];
	if (typeText) return { text: typeText() };
	const showTrace = caught.type !== 'about:blank' || caught.status >= 500;
	return { text: statusText(caught.status), traceId: showTrace ? caught.traceId : undefined };
}
