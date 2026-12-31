import type { components } from '#lib/api/schema.js';
import { m } from '#lib/paraglide/messages.js';
import { getLocale } from '#lib/paraglide/runtime.js';

type Schemas = components['schemas'];

// sveltekit.md, «Verificación»: each repository completes it with what it adds to
// IdentityDocument and to IdentityPhoto. One without its text does not compile.
export const documentText: Record<Schemas['IdentityDocument'], () => string> = {
	national_id: m.verification_national_id,
	passport: m.verification_passport
};

export const photoText: Record<Schemas['IdentityPhoto'], () => string> = {
	id_front: m.verification_id_front,
	id_back: m.verification_id_back,
	passport: m.verification_passport_page,
	face: m.verification_face
};

/** The name of a country, by its ISO 3166-1 code. */
export function countryName(code: string): string {
	const name = new Intl.DisplayNames([getLocale()], { type: 'region' }).of(code);
	if (name === undefined) throw new Error(`${code} is not a country`);
	return name;
}

/** A moment, in the time zone of whoever reads it. */
export function moment(value: string): string {
	return new Intl.DateTimeFormat(getLocale(), { dateStyle: 'medium', timeStyle: 'short' }).format(
		new Date(value)
	);
}

/** The day of a moment, in the time zone of whoever reads it. */
export function day(value: string): string {
	return new Intl.DateTimeFormat(getLocale(), { dateStyle: 'long' }).format(new Date(value));
}
