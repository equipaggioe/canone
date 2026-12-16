import { afterEach, describe, expect, it, vi } from 'vitest';
import { chosenMode } from '#lib/theme.js';

/** A localStorage with what the user chose, if anything. */
function storageWith(saved: Record<string, string>): Storage {
	return {
		getItem: (key: string) => saved[key] ?? null
	} as Storage;
}

describe('chosenMode', () => {
	afterEach(() => vi.unstubAllGlobals());

	it('starts as the mode of the system', () => {
		vi.stubGlobal('localStorage', storageWith({}));
		expect(chosenMode()).toBe('system');
	});

	it('keeps the mode the user chose', () => {
		vi.stubGlobal('localStorage', storageWith({ mode: 'dark' }));
		expect(chosenMode()).toBe('dark');
	});
});
