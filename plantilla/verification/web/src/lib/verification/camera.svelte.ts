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

// The largest a camera has, up to 4K: a document is read.
const size: MediaTrackConstraints = { width: { ideal: 3840 }, height: { ideal: 2160 } };

function stop(stream: MediaStream): void {
	stream.getTracks().forEach((track) => track.stop());
}

/** Whether a camera focuses by itself, or its browser does not tell. */
function focuses(stream: MediaStream): boolean {
	const modes: unknown = stream
		.getVideoTracks()
		.map((track) => Reflect.get(track.getCapabilities(), 'focusMode'))
		.at(0);
	return !Array.isArray(modes) || modes.includes('continuous');
}

/** The other cameras that look away from the person. */
async function others(stream: MediaStream): Promise<string[]> {
	const used = stream.getVideoTracks().map((track) => track.getSettings().deviceId);
	return (await navigator.mediaDevices.enumerateDevices())
		.filter((device) => device instanceof InputDeviceInfo)
		.filter((device) => device.getCapabilities().facingMode?.includes('environment'))
		.map((device) => device.deviceId)
		.filter((id) => !used.includes(id));
}

/**
 * Opens a camera. A phone with several at its back may give the wide one, which has a fixed focus
 * and blurs a document held near: another one that focuses goes instead (sveltekit.md,
 * «Verificación»). A phone opens one at a time, so each closes before the next.
 */
async function open(facing: Facing): Promise<MediaStream> {
	const ask = (video: MediaTrackConstraints) =>
		navigator.mediaDevices.getUserMedia({ audio: false, video: { ...video, ...size } });
	// A laptop has one camera, and facingMode without exact takes it.
	const first = await ask({ facingMode: facing });
	const ids = facing === 'user' || focuses(first) ? [] : await others(first);
	if (ids.length === 0) return first;
	stop(first);
	for (const id of ids) {
		const other = await ask({ deviceId: { exact: id } });
		if (focuses(other)) return other;
		stop(other);
	}
	return ask({ facingMode: facing });
}

/** The camera of the device, in a <video> of the page. */
export class Camera {
	status = $state<CameraStatus>('opening');
	/** What the camera gives while it is open, for a video call that shows it to whoever asks. */
	track = $state.raw<MediaStreamTrack | null>(null);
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
				this.track = null;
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
			const stream = await open(facing);
			if (closing.aborted) return stop(stream);
			closing.addEventListener('abort', () => stop(stream));
			// The camera was unplugged, or the person took the permission back.
			for (const track of stream.getTracks()) {
				track.addEventListener('ended', () => (this.status = 'failed'));
			}
			video.srcObject = stream;
			await video.play();
			this.track = stream.getVideoTracks()[0] ?? null;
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
