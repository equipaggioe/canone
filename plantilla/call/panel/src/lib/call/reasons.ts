import type { components } from '#lib/api/schema.js';
import { m } from '#lib/paraglide/messages.js';

// sveltekit.md, «Videollamada»: each repository completes it with what it adds to CallReason.
export const reasonText: Record<components['schemas']['CallReason'], () => string> = {
	verification: m.call_reason_verification
};
