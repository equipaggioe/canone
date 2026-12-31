import { describe, expect, it } from 'vitest';
import { crop, fit } from '#lib/verification/photo.js';

describe('crop', () => {
	it('takes the sides off a picture that is wider', () => {
		expect(crop(1920, 1080, 1)).toEqual({ x: 420, y: 0, width: 1080, height: 1080 });
	});

	it('takes the top and the bottom off a picture that is taller', () => {
		expect(crop(1080, 1920, 3 / 2)).toEqual({ x: 0, y: 600, width: 1080, height: 720 });
	});

	it('keeps whole a picture with the ratio', () => {
		expect(crop(1500, 1000, 3 / 2)).toEqual({ x: 0, y: 0, width: 1500, height: 1000 });
	});
});

describe('fit', () => {
	it('shrinks to the longest side with the same ratio', () => {
		expect(fit(crop(3840, 2160, 3 / 2))).toEqual({ width: 2000, height: 1333 });
	});

	it('never grows a small picture', () => {
		expect(fit(crop(640, 480, 3 / 2))).toEqual({ width: 640, height: 427 });
	});
});
