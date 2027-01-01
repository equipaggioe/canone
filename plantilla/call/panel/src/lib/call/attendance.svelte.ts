/** How often the panel says that whoever uses it still attends: the server forgets it in 3 minutes. */
const each = 60_000;

/**
 * Whether whoever uses the panel attends the calls (sveltekit.md, «Videollamada»). It goes on from one
 * page of the panel to another, and ends when the tab closes.
 */
export class Attendance {
	on = $state(false);
	/** The server did not take the last renewal: soon nobody will be able to call. */
	lost = $state(false);

	readonly #attend: () => Promise<unknown>;
	readonly #leave: () => Promise<unknown>;
	#timer: ReturnType<typeof setInterval> | undefined;

	/**
	 * @param attend Tells the server that this person attends.
	 * @param leave Tells it that it does not. The page may be closing: its request outlives it.
	 */
	constructor(attend: () => Promise<unknown>, leave: () => Promise<unknown>) {
		this.#attend = attend;
		this.#leave = leave;
	}

	/** Starts to attend, once the server took it. */
	async start(): Promise<void> {
		await this.#attend();
		if (this.on) return;
		this.on = true;
		this.#timer = setInterval(() => void this.#renew(), each);
		window.addEventListener('pagehide', this.#closed);
	}

	/** Attends no more. */
	async stop(): Promise<void> {
		this.on = false;
		this.lost = false;
		clearInterval(this.#timer);
		window.removeEventListener('pagehide', this.#closed);
		await this.#leave();
	}

	readonly #closed = () => void this.stop().catch(() => undefined);

	async #renew(): Promise<void> {
		try {
			await this.#attend();
			this.lost = false;
		} catch {
			// The next minute tries again.
			this.lost = this.on;
		}
	}
}
