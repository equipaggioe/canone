import type { Attachment } from 'svelte/attachments';
import { CLOSED, PROTOCOL, REFUSED, type Candidate, type Sent, type Signal } from './signals.js';

/** Who a side is: the person that calls, or the operator that attends. */
export type Side = 'guest' | 'host';

/** Where a side enters its room, and the key that opens it. */
export interface Entry {
	url: string;
	key: string;
}

/** How a call is. */
export type CallStatus =
	/** It asks for the camera and the microphone. */
	| 'opening'
	/** The browser does not give them, and why. */
	| 'denied'
	| 'missing'
	| 'busy'
	| 'unsupported'
	/** In the room, and the other side is not. */
	| 'waiting'
	| 'connecting'
	| 'connected'
	/** It was connected, and looks for the way back. */
	| 'reconnecting'
	/** Somebody hung up, or the time of the room ended. */
	| 'ended'
	/** The same side went on somewhere else, as in another tab. */
	| 'elsewhere'
	/** The server does not let this side in, or something broke. */
	| 'failed';

const over = new Set<CallStatus>(['ended', 'elsewhere', 'failed']);

// The errors of getUserMedia that the person can do something about, by their name.
const troubles = new Map<string, CallStatus>([
	['NotAllowedError', 'denied'],
	['SecurityError', 'denied'],
	['NotFoundError', 'missing'],
	['OverconstrainedError', 'missing'],
	['NotReadableError', 'busy'],
	['AbortError', 'busy']
]);

// What a face needs. With mobile data the browser lowers it by itself.
const longest = 640;
const camera: MediaTrackConstraints = {
	facingMode: 'user',
	width: { ideal: longest },
	height: { ideal: 480 },
	frameRate: { ideal: 20 }
};
/** What a side sends of its video at most: a call by coturn costs its server twice this. */
const bitrate = 500_000;

/** How long a cut is left alone: most of them heal. */
const healTime = 2_000;
/** How long the room has to answer: a browser takes long to notice that its network changed. */
const answerTime = 4_000;
/** The first and the longest wait to come back to the room. */
const firstWait = 500;
const longestWait = 5_000;

/** What a call waits for: a cut that heals, an answer of the room, and its turn to come back. */
const waits = ['heal', 'answer', 'back'] as const;
type Wait = (typeof waits)[number];

const stop = (stream: MediaStream | null): void =>
	stream?.getTracks().forEach((track) => track.stop());

/** Plays a stream in a <video> or an <audio>, and another one when it changes. */
export function playing(stream: MediaStream | null): Attachment<HTMLMediaElement> {
	return (element) => {
		element.srcObject = stream;
		return () => {
			element.srcObject = null;
		};
	};
}

/**
 * A side of a video call: its camera and its microphone, its room in Equipaggio, and the way to the
 * other side, which it looks for again after each cut (sveltekit.md, «Videollamada»).
 *
 * The two sides run this same code. The operator makes the offers of a new connection, and if two
 * cross, the one of the operator stands.
 */
export class VideoCall {
	status = $state<CallStatus>('opening');
	/** What this side sends, to show it its own picture. */
	local = $state.raw<MediaStream | null>(null);
	/** What the other side sends. */
	remote = $state.raw<MediaStream | null>(null);
	muted = $state(false);
	/** Whether this side turned its camera off. */
	dark = $state(false);

	readonly #side: Side;
	readonly #enter: () => Promise<Entry>;
	readonly #onchange: () => void;
	readonly #closing = new AbortController();

	#entry: Entry | null = null;
	#socket: WebSocket | null = null;
	#connection: RTCPeerConnection | null = null;
	#notes: RTCDataChannel | null = null;
	#video: RTCRtpSender | null = null;
	/** The track of another camera that goes in place of the one of the call, as of a photo. */
	#lent: MediaStreamTrack | null = null;
	/** Whether the camera of the call is off for a photo. */
	#released = false;
	#servers: RTCIceServer[] = [];
	#relay = false;
	#wasConnected = false;
	#attempt = 0;
	/** Whether the room refused the last key, before it let anyone in. */
	#refused = false;
	/** The paths of the other side that came before its description. */
	#early: Candidate['data'][] = [];
	/** One signal is applied after another. */
	#last: Promise<void> = Promise.resolve();
	#timers: Partial<Record<Wait, ReturnType<typeof setTimeout>>> = {};

	/**
	 * @param side Who this is.
	 * @param enter Asks the server of the product for the key of this side.
	 * @param onchange What the server of the product keeps of the call may have changed: the other
	 * side told it, or came back.
	 */
	constructor(side: Side, enter: () => Promise<Entry>, onchange: () => void = () => {}) {
		this.#side = side;
		this.#enter = enter;
		this.#onchange = onchange;
	}

	/** Whether the call ended for this side: to come back, the page starts another one. */
	get over(): boolean {
		return over.has(this.status);
	}

	/**
	 * Opens the camera and the microphone, and enters the room. It goes after a click: without one,
	 * a browser plays no sound. Again after a trouble with the camera, it asks for it again.
	 */
	async start(): Promise<void> {
		this.status = 'opening';
		if (!('mediaDevices' in navigator)) {
			this.status = 'unsupported';
			return;
		}
		try {
			const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: camera });
			// It hung up while the browser asked for the permission.
			if (this.#closing.signal.aborted) return stop(stream);
			this.local = stream;
		} catch (error) {
			const trouble = error instanceof DOMException ? troubles.get(error.name) : undefined;
			this.#finish(trouble ?? 'failed');
			if (!trouble) throw error;
			return;
		}
		const { signal } = this.#closing;
		// The person has to be looking; the operator may look at something else meanwhile.
		if (this.#side === 'guest') {
			document.addEventListener('visibilitychange', () => void this.#see(), { signal });
		}
		// The network is back: no need to wait.
		window.addEventListener('online', () => this.#timers.back && this.#open(), { signal });
		this.status = 'waiting';
		await this.#admit();
	}

	/** Leaves the room and turns the camera off. To hang up for both, the server ends the call. */
	close(): void {
		this.#finish('ended');
	}

	/** Silences the microphone, or not. */
	mute(muted: boolean): void {
		this.muted = muted;
		for (const track of this.local?.getAudioTracks() ?? []) track.enabled = !muted;
	}

	/** Turns the picture of this side off, or on. */
	darken(dark: boolean): void {
		this.dark = dark;
		const tracks = this.local?.getVideoTracks() ?? [];
		for (const track of tracks) track.enabled = !dark;
		// The device took the camera away: it goes back on with another one.
		if (!dark && !this.#released && tracks.some((track) => track.readyState === 'ended')) {
			void this.reclaim();
		}
	}

	/**
	 * Gives the camera back to the device, for a photo: a phone opens one at a time. The call goes
	 * on with its sound.
	 */
	async release(): Promise<void> {
		this.#released = true;
		for (const track of this.local?.getVideoTracks() ?? []) track.stop();
		await this.#send(null);
	}

	/** Sends another camera meanwhile, so the other side sees what the photo will be. */
	async lend(track: MediaStreamTrack | null): Promise<void> {
		this.#lent = track;
		await this.#send(track);
	}

	/**
	 * Opens the camera of the call again, after release(). If the device does not give it, the
	 * picture of this side stays off, and darken(false) tries again.
	 */
	async reclaim(): Promise<void> {
		this.#lent = null;
		this.#released = false;
		if (this.#closing.signal.aborted) return;
		let fresh: MediaStream;
		try {
			fresh = await navigator.mediaDevices.getUserMedia({ audio: false, video: camera });
		} catch (error) {
			if (!(error instanceof DOMException && troubles.has(error.name))) throw error;
			this.dark = true;
			return this.#send(null);
		}
		if (this.#closing.signal.aborted) return stop(fresh);
		const [track] = fresh.getVideoTracks();
		if (!track) return;
		track.enabled = !this.dark;
		// Another stream: the <video> that shows it has to notice.
		this.local = new MediaStream([...(this.local?.getAudioTracks() ?? []), track]);
		await this.#send(track);
	}

	/** Tells the other side to ask its server how the call is, as after the order of a photo. */
	notify(): void {
		if (this.#notes?.readyState === 'open') this.#notes.send('changed');
	}

	/** Stops what this side shows while nobody looks at the page, and opens it when it is back. */
	async #see(): Promise<void> {
		const [track] = this.local?.getVideoTracks() ?? [];
		const seen = document.visibilityState !== 'hidden';
		if (this.#lent) this.#lent.enabled = seen;
		if (!track || this.#released) return;
		if (!seen) {
			track.enabled = false;
			return;
		}
		// A phone ends the camera of a page that is not seen.
		if (track.readyState === 'ended') await this.reclaim();
		else track.enabled = !this.dark;
	}

	async #send(track: MediaStreamTrack | null): Promise<void> {
		await this.#video?.replaceTrack(track);
		if (track) await this.#limit();
	}

	/** Keeps the video under its bitrate, and at the size of a call, whatever camera gives it. */
	async #limit(): Promise<void> {
		const sender = this.#video;
		if (!sender?.track) return;
		const { width = longest, height = longest } = sender.track.getSettings();
		const parameters = sender.getParameters();
		for (const encoding of parameters.encodings) {
			encoding.maxBitrate = bitrate;
			encoding.scaleResolutionDownBy = Math.max(1, Math.max(width, height) / longest);
		}
		// A browser that does not take it sends what it chooses.
		await sender.setParameters(parameters).catch(() => undefined);
	}

	/** Asks for a key, and enters with it. */
	async #admit(): Promise<void> {
		try {
			this.#entry = await this.#enter();
		} catch (error) {
			this.#finish('failed');
			throw error;
		}
		this.#open();
	}

	#open(): void {
		this.#clear('back');
		if (this.over || !this.#entry) return;
		const socket = new WebSocket(this.#entry.url, [PROTOCOL, this.#entry.key]);
		this.#socket = socket;
		socket.onmessage = ({ data }: MessageEvent<string>) => {
			if (socket === this.#socket) this.#take(JSON.parse(data));
		};
		socket.onclose = ({ code }) => {
			if (socket === this.#socket) this.#dropped(code);
		};
	}

	/** Comes back to the room, or ends. */
	#dropped(code: number): void {
		this.#socket = null;
		this.#clear('answer');
		if (code === CLOSED.ended) return this.#finish('ended');
		if (code === CLOSED.elsewhere) return this.#finish('elsewhere');
		if (REFUSED.has(code)) return this.#finish('failed');
		if (code === CLOSED.unknown) {
			// A new key, once: a room that refuses that one too refuses them all.
			if (this.#refused) return this.#finish('failed');
			this.#refused = true;
			return void this.#admit().catch(() => undefined);
		}
		const wait = Math.min(longestWait, firstWait * 2 ** this.#attempt++);
		this.#set('back', wait * (0.5 + Math.random() / 2), () => this.#open());
	}

	#tell(message: Sent): void {
		if (this.#socket?.readyState === WebSocket.OPEN) this.#socket.send(JSON.stringify(message));
	}

	#take(signal: Signal): void {
		switch (signal.type) {
			case 'ready':
				this.#attempt = 0;
				this.#refused = false;
				this.#servers = signal.data.iceServers;
				this.#relay = signal.data.relayOnly;
				if (signal.data.peer) this.#meet();
				break;
			case 'peer_joined':
				this.#meet();
				break;
			case 'peer_left':
				this.#part();
				this.status = 'waiting';
				break;
			case 'ice_servers':
				this.#clear('answer');
				this.#servers = signal.data.iceServers;
				this.#queue((connection) => this.#again(connection));
				break;
			case 'description':
				this.#queue((connection) => this.#describe(connection, signal.data));
				break;
			case 'candidate':
				this.#queue(async (connection) => {
					if (connection.remoteDescription) await connection.addIceCandidate(signal.data);
					else this.#early.push(signal.data);
				});
				break;
			case 'error':
				console.warn('The room did not take a signal', signal.data);
		}
	}

	/**
	 * Applies a signal after the ones before it. One of a connection that another replaced is left
	 * out; one that fails looks for the way again.
	 */
	#queue(work: (connection: RTCPeerConnection) => Promise<void>): void {
		const connection = this.#connection;
		if (!connection) return;
		this.#last = this.#last.then(async () => {
			if (connection !== this.#connection) return;
			try {
				await work(connection);
			} catch (error) {
				if (connection !== this.#connection) return;
				console.warn('A signal of the call failed', error);
				this.#restart();
			}
		});
	}

	/**
	 * Starts a connection from nothing, each time the two are in the room: a side cannot know
	 * whether the other kept its own.
	 */
	#meet(): void {
		this.#part();
		const configuration = this.#configuration();
		const connection = new RTCPeerConnection(configuration);
		this.#connection = connection;
		this.status = this.#wasConnected ? 'reconnecting' : 'connecting';
		connection.onconnectionstatechange = () => this.#moved(connection);
		connection.ontrack = ({ streams }) => (this.remote = streams[0] ?? null);
		connection.onicecandidate = ({ candidate }) => {
			if (!candidate?.candidate || connection !== this.#connection) return;
			const { candidate: path, sdpMid, sdpMLineIndex, usernameFragment } = candidate;
			const data = { candidate: path, sdpMid, sdpMLineIndex, usernameFragment };
			this.#tell({ type: 'candidate', data });
		};
		const notes = connection.createDataChannel('notes', { negotiated: true, id: 0 });
		notes.onmessage = () => this.#onchange();
		this.#notes = notes;
		const stream = this.local;
		for (const track of stream?.getTracks() ?? []) {
			const sender = connection.addTrack(track, stream!);
			if (track.kind === 'video') this.#video = sender;
		}
		this.#queue(async () => {
			if (this.#lent) await this.#video?.replaceTrack(this.#lent);
			await this.#limit();
			if (this.#side === 'host') await this.#offer(connection);
		});
	}

	#configuration(): RTCConfiguration {
		return {
			iceServers: this.#servers,
			iceTransportPolicy: this.#relay ? 'relay' : 'all'
		};
	}

	/** Forgets the connection with the other side. */
	#part(): void {
		this.#clear('heal');
		this.#clear('answer');
		this.#connection?.close();
		this.#connection = null;
		this.#notes = null;
		this.#video = null;
		this.#early = [];
		this.remote = null;
	}

	#moved(connection: RTCPeerConnection): void {
		if (connection !== this.#connection) return;
		switch (connection.connectionState) {
			case 'connected':
				this.#clear('heal');
				this.#wasConnected = true;
				this.status = 'connected';
				this.#onchange();
				break;
			case 'disconnected':
				this.status = 'reconnecting';
				this.#set('heal', healTime, () => this.#restart());
				break;
			case 'failed':
				this.status = this.#wasConnected ? 'reconnecting' : 'connecting';
				this.#restart();
		}
	}

	/**
	 * Looks for another path, with new servers: coturn refuses a credential that expired. A room
	 * that does not answer is a dead connection, which the browser did not notice.
	 */
	#restart(): void {
		this.#clear('heal');
		// Without a room, the next one starts from nothing.
		if (this.#timers.answer || this.#socket?.readyState !== WebSocket.OPEN) return;
		this.#tell({ type: 'ice_servers' });
		this.#set('answer', answerTime, () => {
			const socket = this.#socket;
			this.#socket = null;
			socket?.close();
			this.#open();
		});
	}

	async #again(connection: RTCPeerConnection): Promise<void> {
		connection.setConfiguration(this.#configuration());
		connection.restartIce();
		if (connection.signalingState === 'stable') await this.#offer(connection);
	}

	async #offer(connection: RTCPeerConnection): Promise<void> {
		await connection.setLocalDescription(await connection.createOffer());
		this.#describeSelf(connection, 'offer');
	}

	#describeSelf(connection: RTCPeerConnection, type: 'offer' | 'answer'): void {
		const sdp = connection.localDescription?.sdp;
		if (sdp) this.#tell({ type: 'description', data: { type, sdp } });
	}

	async #describe(
		connection: RTCPeerConnection,
		description: { type: 'offer' | 'answer'; sdp: string }
	): Promise<void> {
		if (description.type === 'answer') {
			if (connection.signalingState !== 'have-local-offer') return;
			await connection.setRemoteDescription(description);
			return this.#hurry(connection);
		}
		if (connection.signalingState !== 'stable') {
			// transversal.md: the person leaves its own offer, and the operator does not.
			if (this.#side === 'host') return;
			await connection.setLocalDescription({ type: 'rollback' });
		}
		await connection.setRemoteDescription(description);
		await this.#hurry(connection);
		await connection.setLocalDescription(await connection.createAnswer());
		this.#describeSelf(connection, 'answer');
	}

	/** Adds the paths that came early. */
	async #hurry(connection: RTCPeerConnection): Promise<void> {
		for (const path of this.#early.splice(0)) await connection.addIceCandidate(path);
	}

	#finish(status: CallStatus): void {
		// What can be fixed starts again.
		if (!over.has(status)) {
			this.status = status;
			return;
		}
		if (this.over) return;
		this.status = status;
		this.#closing.abort();
		for (const name of waits) this.#clear(name);
		this.#part();
		const socket = this.#socket;
		this.#socket = null;
		// 1000 frees the place at once; without it, the room waits for this side to come back.
		socket?.close(CLOSED.ended);
		stop(this.local);
		this.local = null;
	}

	#set(name: Wait, wait: number, work: () => void): void {
		this.#clear(name);
		this.#timers[name] = setTimeout(() => {
			delete this.#timers[name];
			work();
		}, wait);
	}

	#clear(name: Wait): void {
		clearTimeout(this.#timers[name]);
		delete this.#timers[name];
	}
}
