import type { Reroute } from '@sveltejs/kit/hooks';
import { deLocalizeUrl } from '#lib/paraglide/runtime.js';

// sveltekit.md, «Idiomas»: maps a localized URL to the route that renders it.
export const reroute: Reroute = (request) => deLocalizeUrl(request.url).pathname;
