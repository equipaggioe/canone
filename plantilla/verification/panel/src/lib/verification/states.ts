import type { components } from '#lib/api/schema.js';
import { m } from '#lib/paraglide/messages.js';

type Schemas = components['schemas'];

/** The states whoever decides sees: a draft is of its person. */
export const statusText = {
	submitted: m.verification_status_submitted,
	returned: m.verification_status_returned,
	approved: m.verification_status_approved,
	rejected: m.verification_status_rejected
} satisfies Record<Exclude<Schemas['VerificationStatus'], 'draft'>, () => string>;

export type Status = keyof typeof statusText;

export const statuses = Object.keys(statusText) as Status[];

export const methodText: Record<Schemas['VerificationMethod'], () => string> = {
	photos: m.verification_method_photos,
	in_person: m.verification_method_in_person,
	video_call: m.verification_method_video_call
};

export const outcomeText: Record<Schemas['VerificationOutcome'], () => string> = {
	approved: m.verification_approve,
	returned: m.verification_return,
	rejected: m.verification_reject
};
