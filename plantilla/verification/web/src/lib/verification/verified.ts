import type { components } from '#lib/api/schema.js';
import type { Facing } from './camera.svelte.js';

/** How a photo is taken: with which camera, and what the guide over it looks like. */
export interface Shot {
	facing: Facing;
	/** The width of the photo over its height. */
	ratio: number;
	/** The width of what goes inside the guide over its height, and whether it is an oval. */
	guide: { ratio: number; oval: boolean };
}

// sveltekit.md, «Verificación»: each repository completes it, as verified.py in the server.

/** The version of the privacy notice of /privacy the person accepts, which the server keeps. */
export const NOTICE = '2026-12';

// ISO/IEC 7810: a card is ID-1, 85.60 × 53.98 mm, and the page of a passport, ID-3, 125 × 88 mm.
const card: Shot = {
	facing: 'environment',
	ratio: 3 / 2,
	guide: { ratio: 85.6 / 53.98, oval: false }
};

/** How each photo is taken. One the product adds to IdentityPhoto does not compile without it. */
export const SHOTS: Record<components['schemas']['IdentityPhoto'], Shot> = {
	id_front: card,
	id_back: card,
	passport: { facing: 'environment', ratio: 3 / 2, guide: { ratio: 125 / 88, oval: false } },
	face: { facing: 'user', ratio: 3 / 4, guide: { ratio: 3 / 4, oval: true } }
};
