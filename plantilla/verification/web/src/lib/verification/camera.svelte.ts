import type { Attachment } from 'svelte/attachments';
import { crop, fit } from './photo.js';

/** The camera that looks away from the person, or the one that looks at it. */
export type Facing = 'environment' | 'user';

/** Whether the camera shows, or why it does not. */
export type CameraStatus =
	'opening' | 'open' | 'denied' | 'missing' | 'busy' | 'unsupported' | 'failed';

// The errors of getUserMedia that the person can do something about, by their name.
const reasons = new Map<string, CameraStatus>([
	['NotAllowedError', 'denied'],
	['SecurityError', 'denied'],
	['NotFoundError', 'missing'],
	['OverconstrainedError', 'missing'],
	['NotReadableError', 'busy'],
	['AbortError', 'busy']
]);

/** The camera of the device, in a <video> of the page. */
export class Camera {
	status = $state<CameraStatus>('opening');
	#attempt = $state(0);
	#video: HTMLVideoElement | null = null;

	/**
	 * Shows the camera in the <video> it is attached to, and turns it off when the element goes:
	 * while a track lives, the light of the camera stays on.
	 */
	show(facing: Facing): Attachment<HTMLVideoElement> {
		// Read here, so that retry() attaches it again.
		void this.#attempt;
		return (video) => {
			const closing = new AbortController();
			this.#video = video;
			void this.#open(video, facing, closing.signal);
			return () => {
				closing.abort();
				this.#video = null;
			};
		};
	}

	/** Asks for the camera again. */
	retry(): void {
		this.#attempt++;
	}

	/** Draws in a canvas what the <video> shows with that ratio, not mirrored. */
	take(canvas: HTMLCanvasElement, ratio: number): void {
		const context = canvas.getContext('2d');
		if (!this.#video || this.status !== 'open' || !context) {
			throw new Error('There is no picture to take');
		}
		const area = crop(this.#video.videoWidth, this.#video.videoHeight, ratio);
		const { width, height } = fit(area);
		canvas.width = width;
		canvas.height = height;
		context.drawImage(this.#video, area.x, area.y, area.width, area.height, 0, 0, width, height);
	}

	async #open(video: HTMLVideoElement, facing: Facing, closing: AbortSignal): Promise<void> {
		this.status = 'opening';
		// A page without HTTPS, and the browser some apps open inside them, have no mediaDevices.
		if (!('mediaDevices' in navigator)) {
			this.status = 'unsupported';
			return;
		}
		try {
			const stream = await navigator.mediaDevices.getUserMedia({
				audio: false,
				// The largest it has, up to 4K: a document is read. A laptop has one camera, and
				// facingMode without exact takes it.
				video: { facingMode: facing, width: { ideal: 3840 }, height: { ideal: 2160 } }
			});
			const stop = () => stream.getTracks().forEach((track) => track.stop());
			if (closing.aborted) return stop();
			closing.addEventListener('abort', stop);
			// The camera was unplugged, or the person took the permission back.
			for (const track of stream.getTracks()) {
				track.addEventListener('ended', () => (this.status = 'failed'));
			}
			video.srcObject = stream;
			await video.play();
			this.status = 'open';
		} catch (error) {
			// The page went while the camera opened: nobody waits for it.
			if (closing.aborted) return;
			const reason = error instanceof DOMException ? reasons.get(error.name) : undefined;
			this.status = reason ?? 'failed';
			if (!reason) throw error;
		}
	}
}
