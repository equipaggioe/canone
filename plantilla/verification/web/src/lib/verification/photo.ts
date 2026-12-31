/** The part of a picture that is kept, in its pixels. */
export interface Area {
	x: number;
	y: number;
	width: number;
	height: number;
}

// The longer side of a photo, in pixels: a document is read, and a photo weighs less than 1 MB.
const longest = 2000;
const quality = 0.9;

/** The centered part of a picture with a ratio: what object-fit: cover shows of it. */
export function crop(width: number, height: number, ratio: number): Area {
	const wide = width / height > ratio;
	const area = wide ? { width: height * ratio, height } : { width, height: width / ratio };
	return { ...area, x: (width - area.width) / 2, y: (height - area.height) / 2 };
}

/** The size a part is kept at: its own, or a smaller one with the same ratio. */
export function fit(area: Area): { width: number; height: number } {
	const scale = Math.min(1, longest / Math.max(area.width, area.height));
	return { width: Math.round(area.width * scale), height: Math.round(area.height * scale) };
}

/** Encodes what a canvas shows as a JPEG. */
export function encode(canvas: HTMLCanvasElement): Promise<Blob> {
	return new Promise((done, fail) => {
		canvas.toBlob(
			(blob) => (blob ? done(blob) : fail(new Error('The browser did not encode the photo'))),
			'image/jpeg',
			quality
		);
	});
}

/** What openapi-fetch needs to send a photo: a file goes as multipart, and not as JSON. */
export function upload(photo: Blob) {
	const form = new FormData();
	form.append('file', photo, 'photo.jpg');
	return { body: { file: '' }, bodySerializer: () => form };
}
