import type { components } from '#lib/api/schema.js';

type Schemas = components['schemas'];
type Outcome = Schemas['VerificationOutcome'];
type Method = Schemas['VerificationMethod'];
type Photo = Schemas['IdentityPhoto'];

/** What whoever decides fills in, and the decision the server takes of it. */
export class Decision {
	outcome = $state<Outcome>();
	method = $state<Method>();
	reason = $state('');
	/** The photos to send again. */
	photos = $state<Photo[]>([]);

	/**
	 * Builds the decision on the verification as it was read, or null while something is missing:
	 * an approval says how it was checked; a rejection, why; and a return, also which photos to
	 * repeat. What another outcome filled in stays out, because the server refuses it.
	 */
	on(submittedAt: string): Schemas['DecisionPut'] | null {
		const reason = this.reason.trim();
		const base = { submittedAt, method: null, reason: null, photos: [] };
		if (this.outcome === 'approved' && this.method) {
			return { ...base, outcome: 'approved', method: this.method };
		}
		if (this.outcome === 'rejected' && reason) {
			return { ...base, outcome: 'rejected', reason };
		}
		if (this.outcome === 'returned' && reason && this.photos.length > 0) {
			return { ...base, outcome: 'returned', reason, photos: [...this.photos] };
		}
		return null;
	}
}
