import { error } from '@sveltejs/kit';
import { ApiError, body } from './client.js';
import { describe } from './problems.js';

/**
 * Waits for the call of a load and returns its body. A problem ends the load on the error page
 * with its text (sveltekit.md, «Carga de datos»). The product sends a 401 to its page to sign in.
 */
export async function loaded<T>(call: Promise<{ data?: T }>): Promise<T> {
	try {
		return await body(call);
	} catch (caught) {
		const { text, traceId } = describe(caught);
		error(caught instanceof ApiError ? caught.status : 503, { message: text, traceId });
	}
}
