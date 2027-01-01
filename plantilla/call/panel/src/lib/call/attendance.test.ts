import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { Attendance } from './attendance.svelte.js';

const attend = vi.fn(async () => undefined);
const leave = vi.fn(async () => undefined);
const minute = () => vi.advanceTimersByTimeAsync(60_000);

beforeEach(() => {
	vi.useFakeTimers();
	vi.stubGlobal('window', new EventTarget());
});

afterEach(() => {
	vi.useRealTimers();
	vi.unstubAllGlobals();
	vi.resetAllMocks();
});

it('is renewed each minute until it stops', async () => {
	const attendance = new Attendance(attend, leave);
	await attendance.start();
	expect(attendance.on).toBe(true);
	await minute();
	await minute();
	expect(attend).toHaveBeenCalledTimes(3);
	await attendance.stop();
	await minute();
	expect(attendance.on).toBe(false);
	expect(attend).toHaveBeenCalledTimes(3);
	expect(leave).toHaveBeenCalledTimes(1);
});

it('does not start if the server does not take it', async () => {
	attend.mockRejectedValueOnce(new Error('403'));
	const attendance = new Attendance(attend, leave);
	await expect(attendance.start()).rejects.toThrow('403');
	expect(attendance.on).toBe(false);
});

it('says that a renewal was lost, and tries again', async () => {
	const attendance = new Attendance(attend, leave);
	await attendance.start();
	attend.mockRejectedValueOnce(new Error('503'));
	await minute();
	expect([attendance.on, attendance.lost]).toEqual([true, true]);
	await minute();
	expect([attendance.on, attendance.lost]).toEqual([true, false]);
});

it('ends when the tab closes', async () => {
	const attendance = new Attendance(attend, leave);
	await attendance.start();
	window.dispatchEvent(new Event('pagehide'));
	expect(attendance.on).toBe(false);
	expect(leave).toHaveBeenCalledTimes(1);
});
