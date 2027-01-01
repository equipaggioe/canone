import type { Component } from 'svelte';
import type { components } from '#lib/api/schema.js';
import CallPhoto from '#lib/components/verification/CallPhoto.svelte';
import { m } from '#lib/paraglide/messages.js';
import type { VideoCall } from './video-call.svelte.js';

interface PhotoProps {
	call: VideoCall;
	/** The id of the call. */
	id: string;
	/** The name of the photo, as the reason knows it. */
	photo: string;
	onsent: () => void;
}

/** What the page of a call says and does for a reason to call. */
export interface Reason {
	title: () => string;
	/** What the person has to know before it calls. */
	about: () => string;
	/** When somebody attends, for whoever finds nobody. */
	hours: () => string;
	/** The page the person comes from, and goes back to. */
	back: '/verification';
	/** Takes the photo that the operator asks for; none, if the reason asks for no photo. */
	Photo?: Component<PhotoProps>;
}

// sveltekit.md, «Videollamada»: each repository completes it, as calling.py in the server. A reason
// it adds to CallReason does not compile without its entry.
export const REASONS: Record<components['schemas']['CallReason'], Reason> = {
	verification: {
		title: m.call_verification_title,
		about: m.call_verification_about,
		hours: m.call_verification_hours,
		back: '/verification',
		Photo: CallPhoto
	}
};
