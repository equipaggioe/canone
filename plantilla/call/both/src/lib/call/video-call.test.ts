import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Side } from './video-call.svelte.js';
import { VideoCall } from './video-call.svelte.js';

/** A camera or a microphone that only says whether it runs. */
class Track extends EventTarget {
	enabled = true;
	readyState: 'live' | 'ended' = 'live';
	constructor(
		readonly kind: 'audio' | 'video',
		readonly width = 640
	) {
		super();
	}
	getSettings = () => ({ width: this.width, height: 480 });
	stop = () => (this.readyState = 'ended');
}

class Stream {
	constructor(readonly tracks: Track[]) {}
	getTracks = () => this.tracks;
	getAudioTracks = () => this.tracks.filter((track) => track.kind === 'audio');
	getVideoTracks = () => this.tracks.filter((track) => track.kind === 'video');
}

/** The WebSocket of a room, which the test moves. */
class Socket {
	static readonly OPEN = 1;
	static all: Socket[] = [];
	readyState = Socket.OPEN;
	sent: { type: string; data?: unknown }[] = [];
	closed: number | undefined;
	onmessage?: (event: { data: string }) => void;
	onclose?: (event: { code: number }) => void;
	constructor(
		readonly url: string,
		readonly protocols: string[]
	) {
		Socket.all.push(this);
	}
	send = (text: string) => this.sent.push(JSON.parse(text));
	close = (code?: number) => {
		this.readyState = 3;
		this.closed = code;
	};
	say = (type: string, data?: unknown) =>
		this.onmessage?.({ data: JSON.stringify({ type, data }) });
	drop = (code: number) => {
		this.readyState = 3;
		this.onclose?.({ code });
	};
}

class Notes {
	readyState = 'open';
	sent: string[] = [];
	onmessage?: () => void;
	send = (text: string) => this.sent.push(text);
}

class Sender {
	parameters = { encodings: [{}] };
	constructor(public track: Track | null) {}
	replaceTrack = async (track: Track | null) => void (this.track = track);
	getParameters = () => structuredClone(this.parameters);
	setParameters = async (next: { encodings: object[] }) => void (this.parameters = next);
}

/** A connection with the states of WebRTC, and no network. */
class Connection {
	static all: Connection[] = [];
	connectionState = 'new';
	signalingState = 'stable';
	localDescription: { type: string; sdp: string } | null = null;
	remoteDescription: { type: string; sdp: string } | null = null;
	paths: unknown[] = [];
	restarts = 0;
	senders: Sender[] = [];
	notes = new Notes();
	onconnectionstatechange?: () => void;
	ontrack?: (event: { streams: Stream[] }) => void;
	onicecandidate?: (event: { candidate: unknown }) => void;
	constructor(public configuration: RTCConfiguration) {
		Connection.all.push(this);
	}
	createDataChannel = () => this.notes;
	addTrack = (track: Track) => {
		const sender = new Sender(track);
		this.senders.push(sender);
		return sender;
	};
	createOffer = async () => ({ type: 'offer', sdp: `offer ${this.restarts}` });
	createAnswer = async () => ({ type: 'answer', sdp: 'answer' });
	setLocalDescription = async (next: { type: string; sdp: string }) => {
		if (next.type === 'rollback') {
			this.signalingState = 'stable';
			return;
		}
		this.localDescription = next;
		this.signalingState = next.type === 'offer' ? 'have-local-offer' : 'stable';
	};
	setRemoteDescription = async (next: { type: string; sdp: string }) => {
		if (next.sdp === 'broken') throw new Error('broken');
		this.remoteDescription = next;
		this.signalingState = next.type === 'offer' ? 'have-remote-offer' : 'stable';
	};
	addIceCandidate = async (path: unknown) => void this.paths.push(path);
	setConfiguration = (next: RTCConfiguration) => void (this.configuration = next);
	restartIce = () => void this.restarts++;
	close = () => void (this.connectionState = 'closed');
	move = (state: string) => {
		this.connectionState = state;
		this.onconnectionstatechange?.();
	};
}

const page = Object.assign(new EventTarget(), { visibilityState: 'visible' });
const servers = [{ urls: ['turn:turn.example:3478'] }];
let open: ReturnType<typeof vi.fn>;
let calls: VideoCall[] = [];

const socket = () => Socket.all.at(-1)!;
const connection = () => Connection.all.at(-1)!;
/** Lets the promises in course end, and the timers of that time go off. */
const pass = (time = 0) => vi.advanceTimersByTimeAsync(time);
const types = (from: Socket) => from.sent.map((message) => message.type);

interface Options {
	peer?: boolean;
	relay?: boolean;
	enter?: () => Promise<{ url: string; key: string }>;
	onchange?: () => void;
}

/** A side already in its room. */
async function entered(side: Side, options: Options = {}): Promise<VideoCall> {
	let keys = 0;
	const enter = options.enter ?? (async () => ({ url: 'wss://room', key: `key-${++keys}` }));
	const call = new VideoCall(side, enter, options.onchange);
	calls.push(call);
	await call.start();
	socket().say('ready', {
		peer: options.peer ?? false,
		relayOnly: options.relay ?? false,
		iceServers: servers
	});
	await pass();
	return call;
}

/** The two sides talk. */
async function talking(side: Side, options: Options = {}): Promise<VideoCall> {
	const call = await entered(side, { ...options, peer: true });
	connection().move('connected');
	return call;
}

beforeEach(() => {
	vi.useFakeTimers();
	Socket.all = [];
	Connection.all = [];
	calls = [];
	page.visibilityState = 'visible';
	open = vi.fn(
		async (asked: MediaStreamConstraints) =>
			new Stream(asked.audio ? [new Track('audio'), new Track('video')] : [new Track('video')])
	);
	vi.stubGlobal('WebSocket', Socket);
	vi.stubGlobal('RTCPeerConnection', Connection);
	vi.stubGlobal('MediaStream', Stream);
	vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: open } });
	vi.stubGlobal('document', page);
	vi.stubGlobal('window', new EventTarget());
	vi.spyOn(console, 'warn').mockImplementation(() => undefined);
});

afterEach(() => {
	for (const call of calls) call.close();
	vi.useRealTimers();
	vi.unstubAllGlobals();
	vi.restoreAllMocks();
});

describe('the room', () => {
	it('is entered with the key, in the subprotocol', async () => {
		const call = await entered('guest');
		expect([socket().url, ...socket().protocols]).toEqual(['wss://room', 'video-room', 'key-1']);
		expect(call.status).toBe('waiting');
		expect(Connection.all).toHaveLength(0);
	});

	it('is entered again with the same key after a cut, waiting longer each time', async () => {
		await entered('guest');
		const waits = [];
		for (let attempt = 0; attempt < 6; attempt++) {
			const before = Socket.all.length;
			const from = Date.now();
			socket().drop(1006);
			while (Socket.all.length === before) await pass(50);
			waits.push(Date.now() - from);
		}
		expect(waits[0]).toBeLessThanOrEqual(550);
		expect(waits.at(-1)).toBeGreaterThanOrEqual(2_500);
		expect(Math.max(...waits)).toBeLessThanOrEqual(5_050);
		expect(socket().protocols[1]).toBe('key-1');
	});

	it('is entered at once when the network is back', async () => {
		await entered('guest');
		socket().drop(1006);
		window.dispatchEvent(new Event('online'));
		expect(Socket.all).toHaveLength(2);
	});

	it('asks for another key once, if it does not take the one it has', async () => {
		const call = await entered('guest');
		socket().drop(4401);
		await pass();
		expect(socket().protocols[1]).toBe('key-2');
		socket().drop(4401);
		await pass(10_000);
		expect(call.status).toBe('failed');
		expect(Socket.all).toHaveLength(2);
	});

	it.each([
		[1000, 'ended'],
		[4001, 'elsewhere'],
		[1008, 'failed']
	])('does not come back after a %i', async (code, status) => {
		const call = await talking('guest');
		const camera = call.local;
		socket().drop(code);
		await pass(10_000);
		expect(call.status).toBe(status);
		expect(Socket.all).toHaveLength(1);
		expect(connection().connectionState).toBe('closed');
		expect(camera?.getTracks().every((track) => track.readyState === 'ended')).toBe(true);
	});

	it('fails with the error of the server, if it gives no key', async () => {
		const call = new VideoCall('guest', () => Promise.reject(new Error('The call ended')));
		await expect(call.start()).rejects.toThrow('The call ended');
		expect(call.status).toBe('failed');
	});

	it('is left at once by whoever closes, with its camera off', async () => {
		const call = await entered('guest');
		const camera = call.local;
		call.close();
		expect(socket().closed).toBe(1000);
		expect(camera?.getTracks().every((track) => track.readyState === 'ended')).toBe(true);
	});
});

describe('the camera', () => {
	it.each([
		['NotAllowedError', 'denied'],
		['NotFoundError', 'missing'],
		['NotReadableError', 'busy']
	])('says why it does not open: %s', async (name, status) => {
		open.mockRejectedValueOnce(new DOMException('no', name));
		const call = await new Promise<VideoCall>((done) => {
			const made = new VideoCall('guest', async () => ({ url: 'wss://room', key: 'key' }));
			calls.push(made);
			void made.start().then(() => done(made));
		});
		expect(call.status).toBe(status);
		expect(Socket.all).toHaveLength(0);
		// And it is asked for again.
		await call.start();
		expect(call.status).toBe('waiting');
	});

	it('is not in a page without HTTPS', async () => {
		vi.stubGlobal('navigator', {});
		const call = new VideoCall('guest', async () => ({ url: '', key: '' }));
		await call.start();
		expect(call.status).toBe('unsupported');
	});

	it('goes off if the person hangs up while the browser asks', async () => {
		const call = new VideoCall('guest', async () => ({ url: '', key: '' }));
		const late = new Stream([new Track('video')]);
		open.mockImplementationOnce(async () => {
			call.close();
			return late;
		});
		await call.start();
		expect(late.tracks[0]?.readyState).toBe('ended');
		expect(Socket.all).toHaveLength(0);
	});

	it('sends at most 500 kbps, at the size of a call', async () => {
		await talking('host');
		const [, video] = connection().senders;
		expect(video?.parameters.encodings).toEqual([
			{ maxBitrate: 500_000, scaleResolutionDownBy: 1 }
		]);
	});

	it('is given to a photo and comes back, and the call goes on', async () => {
		const call = await talking('guest');
		const [, video] = connection().senders;
		const before = call.local;
		await call.release();
		expect(video?.track).toBeNull();
		expect(before?.getVideoTracks()[0]?.readyState).toBe('ended');
		const big = new Track('video', 3840) as unknown as MediaStreamTrack;
		await call.lend(big);
		expect(video?.track).toBe(big);
		expect(video?.parameters.encodings).toEqual([
			{ maxBitrate: 500_000, scaleResolutionDownBy: 6 }
		]);
		// A cut in the middle sends the same one.
		socket().say('peer_joined');
		await pass();
		expect(connection().senders[1]?.track).toBe(big);
		await call.reclaim();
		expect(call.local).not.toBe(before);
		expect(connection().senders[1]?.track).toBe(call.local?.getVideoTracks()[0]);
		expect(call.local?.getAudioTracks()).toEqual(before?.getAudioTracks());
	});

	it('of a photo stops too while the person does not look', async () => {
		const call = await talking('guest');
		await call.release();
		const lent = new Track('video', 3840);
		await call.lend(lent as unknown as MediaStreamTrack);
		page.visibilityState = 'hidden';
		page.dispatchEvent(new Event('visibilitychange'));
		expect(lent.enabled).toBe(false);
		page.visibilityState = 'visible';
		page.dispatchEvent(new Event('visibilitychange'));
		await pass();
		expect(lent.enabled).toBe(true);
		// The one of the call stays with the device.
		expect(open).toHaveBeenCalledTimes(1);
	});

	it('stays off if the device does not give it back, until the person turns it on', async () => {
		const call = await talking('guest');
		await call.release();
		open.mockRejectedValueOnce(new DOMException('no', 'NotReadableError'));
		await call.reclaim();
		expect(call.status).toBe('connected');
		expect(call.dark).toBe(true);
		call.darken(false);
		await pass();
		expect(call.dark).toBe(false);
		expect(connection().senders[1]?.track).toBe(call.local?.getVideoTracks()[0]);
		expect(call.local?.getVideoTracks()[0]?.readyState).toBe('live');
	});

	it('is not asked for again once the call ended', async () => {
		const call = await talking('guest');
		await call.release();
		call.close();
		await call.reclaim();
		expect(call.over).toBe(true);
		expect(open).toHaveBeenCalledTimes(1);
	});

	it('stops while the person does not look, and the sound goes on', async () => {
		const call = await talking('guest');
		const look = async (state: string) => {
			page.visibilityState = state;
			page.dispatchEvent(new Event('visibilitychange'));
			await pass();
		};
		await look('hidden');
		expect(call.local?.getVideoTracks()[0]?.enabled).toBe(false);
		expect(call.local?.getAudioTracks()[0]?.enabled).toBe(true);
		await look('visible');
		expect(call.local?.getVideoTracks()[0]?.enabled).toBe(true);
		// A phone ended it meanwhile.
		await look('hidden');
		call.local?.getVideoTracks()[0]?.stop();
		await look('visible');
		expect(call.local?.getVideoTracks()[0]?.readyState).toBe('live');
		// The one it turned off stays off.
		call.darken(true);
		await look('hidden');
		await look('visible');
		expect(call.local?.getVideoTracks()[0]?.enabled).toBe(false);
	});

	it('of the operator goes on while it looks at something else', async () => {
		const call = await talking('host');
		page.visibilityState = 'hidden';
		page.dispatchEvent(new Event('visibilitychange'));
		expect(call.local?.getVideoTracks()[0]?.enabled).toBe(true);
	});

	it('and the microphone go off and on', async () => {
		const call = await talking('guest');
		call.mute(true);
		call.darken(true);
		expect(call.local?.getTracks().map((track) => track.enabled)).toEqual([false, false]);
		call.mute(false);
		call.darken(false);
		expect(call.local?.getTracks().map((track) => track.enabled)).toEqual([true, true]);
	});
});

describe('the connection', () => {
	it('is offered by the operator, once the person is there', async () => {
		const call = await entered('host');
		expect(types(socket())).toEqual([]);
		socket().say('peer_joined');
		await pass();
		expect(call.status).toBe('connecting');
		expect(socket().sent).toEqual([
			{ type: 'description', data: { type: 'offer', sdp: 'offer 0' } }
		]);
		socket().say('description', { type: 'answer', sdp: 'answer' });
		await pass();
		connection().move('connected');
		expect(call.status).toBe('connected');
	});

	it('is answered by the person, with the paths that came early', async () => {
		await entered('guest', { peer: true });
		expect(types(socket())).toEqual([]);
		socket().say('candidate', { candidate: 'early' });
		await pass();
		expect(connection().paths).toEqual([]);
		socket().say('description', { type: 'offer', sdp: 'offer' });
		await pass();
		expect(connection().paths).toEqual([{ candidate: 'early' }]);
		expect(socket().sent).toEqual([
			{ type: 'description', data: { type: 'answer', sdp: 'answer' } }
		]);
	});

	it('goes only by coturn if the room says so', async () => {
		await entered('guest', { peer: true, relay: true });
		expect(connection().configuration).toEqual({
			iceServers: servers,
			iceTransportPolicy: 'relay'
		});
	});

	it('starts from nothing when a side comes back', async () => {
		const call = await talking('host');
		const first = connection();
		socket().say('peer_joined');
		await pass();
		expect(first.connectionState).toBe('closed');
		expect(call.status).toBe('reconnecting');
		// What the old one still says changes nothing.
		first.move('failed');
		expect(types(socket())).toEqual(['description', 'description']);
		connection().move('connected');
		expect(call.status).toBe('connected');
	});

	it('goes on without the room, and waits if the other side left', async () => {
		const call = await talking('guest');
		socket().drop(1006);
		expect(call.status).toBe('connected');
		await pass(1_000);
		socket().say('ready', { peer: false, relayOnly: false, iceServers: servers });
		socket().say('peer_left');
		expect(call.status).toBe('waiting');
		expect(call.remote).toBeNull();
	});

	it('leaves a short cut alone, and looks for another path in a long one', async () => {
		const call = await talking('host');
		connection().move('disconnected');
		expect(call.status).toBe('reconnecting');
		await pass(1_500);
		connection().move('connected');
		await pass(5_000);
		expect(types(socket())).toEqual(['description']);
		// The answer of before, so the next offer starts from a stable connection.
		socket().say('description', { type: 'answer', sdp: 'answer' });
		connection().move('disconnected');
		await pass(2_000);
		expect(types(socket()).at(-1)).toBe('ice_servers');
		const fresh = [{ urls: ['turn:fresh'] }];
		socket().say('ice_servers', { iceServers: fresh });
		await pass();
		expect(connection().configuration.iceServers).toEqual(fresh);
		expect(connection().restarts).toBe(1);
		expect(socket().sent.at(-1)).toEqual({
			type: 'description',
			data: { type: 'offer', sdp: 'offer 1' }
		});
	});

	it('leaves a room that does not answer, and enters it again', async () => {
		await talking('guest');
		const dead = socket();
		connection().move('failed');
		connection().move('failed');
		expect(types(dead)).toEqual(['ice_servers']);
		await pass(4_000);
		expect(Socket.all).toHaveLength(2);
		// What the dead one says late is of nobody.
		dead.drop(1006);
		await pass(6_000);
		expect(Socket.all).toHaveLength(2);
	});

	it('keeps the offer of the operator if two cross', async () => {
		for (const side of ['guest', 'host'] as const) {
			await talking(side);
			socket().say('description', { type: side === 'host' ? 'answer' : 'offer', sdp: 'first' });
			await pass();
			connection().move('failed');
			socket().say('ice_servers', { iceServers: servers });
			await pass();
			expect(connection().signalingState).toBe('have-local-offer');
			socket().say('description', { type: 'offer', sdp: 'crossed' });
			await pass();
			expect(connection().remoteDescription?.sdp).toBe(side === 'host' ? 'first' : 'crossed');
		}
	});

	it('looks for the way again if a signal does not apply', async () => {
		await talking('guest');
		socket().say('description', { type: 'offer', sdp: 'broken' });
		await pass();
		expect(types(socket())).toEqual(['ice_servers']);
	});
});

describe('the other side', () => {
	it('is told to ask the server, and asks when it is back', async () => {
		const onchange = vi.fn();
		const call = await talking('guest', { onchange });
		expect(onchange).toHaveBeenCalledTimes(1);
		connection().notes.onmessage?.();
		expect(onchange).toHaveBeenCalledTimes(2);
		call.notify();
		expect(connection().notes.sent).toEqual(['changed']);
		connection().notes.readyState = 'closed';
		expect(() => call.notify()).not.toThrow();
	});

	it('is seen and heard', async () => {
		const call = await entered('guest', { peer: true });
		const stream = new Stream([new Track('video')]);
		connection().ontrack?.({ streams: [stream] });
		expect(call.remote).toBe(stream);
	});
});
