import createClient, { type Middleware } from 'openapi-fetch';
import { getLocale } from '#lib/paraglide/runtime.js';
import type { paths } from './schema.js';

/** One invalid field or parameter of a validation problem. */
interface FieldError {
	detail: string;
	pointer?: string;
	parameter?: string;
}

/**
 * An error answer of the API, with the members of its problem+json (transversal.md, «Errores»).
 * An answer without one is of type about:blank, with its status.
 */
export class ApiError extends Error {
	readonly type: string;
	readonly status: number;
	readonly traceId?: string;
	readonly errors: FieldError[];

	constructor(status: number, problem: Record<string, unknown>) {
		const text = (key: string) => (typeof problem[key] === 'string' ? problem[key] : undefined);
		super(text('detail') ?? text('title') ?? `HTTP ${status}`);
		this.name = 'ApiError';
		this.type = text('type') ?? 'about:blank';
		this.status = status;
		this.traceId = text('traceId');
		this.errors = Array.isArray(problem.errors) ? problem.errors.filter(isFieldError) : [];
	}
}

/** The request never got an answer: no network, or a server that is down. */
export class NetworkError extends Error {
	override readonly name = 'NetworkError';
}

function isFieldError(item: unknown): item is FieldError {
	return (
		typeof item === 'object' && item !== null && typeof Reflect.get(item, 'detail') === 'string'
	);
}

/**
 * Throws every error answer as an ApiError, so a call returns only on success. A DELETE that
 * finds nothing is done (transversal.md, «Reintentos»): it is what the retry of one that got
 * through finds.
 */
const problems: Middleware = {
	async onResponse({ request, response }) {
		if (response.ok) return;
		if (request.method === 'DELETE' && response.status === 404) {
			return new Response(null, { status: 204 });
		}
		const isProblem = response.headers.get('Content-Type')?.startsWith('application/problem+json');
		const body: unknown = isProblem ? await response.json() : null;
		const problem = typeof body === 'object' && body !== null ? { ...body } : {};
		throw new ApiError(response.status, problem);
	}
};

/** Sends the locale of the page, so the server writes its texts in it. */
const language: Middleware = {
	onRequest({ request }) {
		request.headers.set('Accept-Language', getLocale());
		return request;
	}
};

// transversal.md, «Reintentos»: only an idempotent request is repeated, after a network failure or
// a 502, 503 or 504, up to 3 times with an exponential wait and jitter.
const idempotent = new Set(['GET', 'HEAD', 'OPTIONS', 'PUT', 'DELETE']);
const retried = new Set([502, 503, 504]);
const retries = 3;
const firstWait = 500;

function wait(attempt: number): Promise<void> {
	const ceiling = firstWait * 2 ** attempt;
	return new Promise((done) => setTimeout(done, Math.random() * ceiling));
}

type Fetch = (request: Request) => Promise<Response>;

/** Wraps a fetch so it repeats an idempotent request that the network or a restart lost. */
function retrying(base: Fetch): Fetch {
	return async (request) => {
		const last = idempotent.has(request.method) ? retries : 0;
		for (let attempt = 0; ; attempt++) {
			try {
				const response = await base(request.clone());
				if (!retried.has(response.status) || attempt === last) return response;
			} catch (error) {
				// fetch rejects a network failure with a TypeError; anything else is not retried.
				if (!(error instanceof TypeError)) throw error;
				if (attempt === last) throw new NetworkError(error.message, { cause: error });
			}
			await wait(attempt);
		}
	};
}

/**
 * A client of the API over a fetch: in a load, the fetch of the event, which lets invalidate()
 * run it again. No baseUrl: the routes of the OpenAPI start with /api, on the same origin.
 */
export function apiFor(base: Fetch) {
	const client = createClient<paths>({ fetch: retrying(base) });
	client.use(language, problems);
	return client;
}

/** The client of the code that runs outside a load. */
export const api = apiFor((request) => fetch(request));

/** Returns the body of a call that answered one; an error answer already threw. */
export async function body<T>(call: Promise<{ data?: T }>): Promise<T> {
	const { data } = await call;
	if (data === undefined) throw new Error('The API answered without a body');
	return data;
}
