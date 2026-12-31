import { describe, expect, it } from 'vitest';
import { Decision } from '#lib/verification/decision.svelte.js';

const at = '2026-12-30T10:00:00Z';

/** A decision with everything filled in, as if the operator had changed its mind. */
function filled(outcome: Decision['outcome']): Decision {
	const decision = new Decision();
	decision.outcome = outcome;
	decision.method = 'photos';
	decision.reason = '  It is blurry  ';
	decision.photos = ['id_front'];
	return decision;
}

describe('Decision', () => {
	it('is nothing until an outcome is picked', () => {
		expect(filled(undefined).on(at)).toBeNull();
	});

	it('approves with how it was checked, and without the reason', () => {
		expect(filled('approved').on(at)).toEqual({
			outcome: 'approved',
			submittedAt: at,
			method: 'photos',
			reason: null,
			photos: []
		});
	});

	it('rejects with why, and without the photos', () => {
		expect(filled('rejected').on(at)).toEqual({
			outcome: 'rejected',
			submittedAt: at,
			method: null,
			reason: 'It is blurry',
			photos: []
		});
	});

	it('returns with why and which photos', () => {
		expect(filled('returned').on(at)).toEqual({
			outcome: 'returned',
			submittedAt: at,
			method: null,
			reason: 'It is blurry',
			photos: ['id_front']
		});
	});

	it('waits for what each outcome needs', () => {
		const approval = filled('approved');
		approval.method = undefined;
		const rejection = filled('rejected');
		rejection.reason = '   ';
		const back = filled('returned');
		back.photos = [];
		expect([approval, rejection, back].map((decision) => decision.on(at))).toEqual([
			null,
			null,
			null
		]);
	});
});
