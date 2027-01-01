/** What a room of Equipaggio sends to each side, by its WebSocket (sveltekit.md, «Videollamada»). */
export type Signal =
	| { type: 'ready'; data: { peer: boolean; relayOnly: boolean; iceServers: RTCIceServer[] } }
	| { type: 'peer_joined' | 'peer_left' }
	| { type: 'ice_servers'; data: { iceServers: RTCIceServer[] } }
	| Description
	| Candidate
	| { type: 'error'; data: unknown };

/** An offer or an answer, which reaches the other side as it is. */
export interface Description {
	type: 'description';
	data: { type: 'offer' | 'answer'; sdp: string };
}

/** A path to whoever sends it. */
export interface Candidate {
	type: 'candidate';
	data: {
		candidate: string;
		sdpMid: string | null;
		sdpMLineIndex: number | null;
		usernameFragment: string | null;
	};
}

/** What a side sends: a signal to the other, or the request of new servers. */
export type Sent = Description | Candidate | { type: 'ice_servers' };

/** The subprotocol of a room; the key of the side goes after it. */
export const PROTOCOL = 'video-room';

/** How a room says why it closed a connection. */
export const CLOSED = {
	/** The room ended, or its time did. */
	ended: 1000,
	/** The same key came in from somewhere else. */
	elsewhere: 4001,
	/** The key does not work, or another one took its place. */
	unknown: 4401
};

// It sent something the room does not take, or too much: to come back would repeat it.
export const REFUSED = new Set([1003, 1008]);
