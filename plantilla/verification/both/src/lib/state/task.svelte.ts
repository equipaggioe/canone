import { describe, type Failure } from '#lib/api/problems.js';

/** A change the person asks for: whether it runs, and what failed. */
export class Task {
	busy = $state(false);
	failure = $state.raw<Failure | null>(null);

	/** Runs a change, keeps its problem on screen, and tells whether it got through. */
	async run(change: () => Promise<unknown>): Promise<boolean> {
		this.busy = true;
		this.failure = null;
		try {
			await change();
			return true;
		} catch (caught) {
			this.failure = describe(caught);
			return false;
		} finally {
			this.busy = false;
		}
	}
}
