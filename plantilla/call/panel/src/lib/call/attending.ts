import { api } from '#lib/api/client.js';
import { Attendance } from './attendance.svelte.js';

/** The attendance of whoever uses the panel: one for all its pages. */
export const attendance = new Attendance(
	() => api.PUT('/api/video-calls/attendance'),
	() => api.DELETE('/api/video-calls/attendance', { keepalive: true })
);
