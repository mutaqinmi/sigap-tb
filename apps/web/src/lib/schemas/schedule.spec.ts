import { describe, expect, it } from 'vitest';
import { scheduleSchema } from './schedule.ts';

const valid = { date: '2999-01-07', start: '08:00', end: '11:30', quota: '6' };
const fields = (input: object) =>
	scheduleSchema.safeParse(input).error?.issues.map((issue) => issue.path[0]) ?? [];

describe('scheduleSchema', () => {
	it('accepts a complete session', () => {
		expect(fields(valid)).toEqual([]);
	});

	it('requires the date and both times', () => {
		expect(fields({})).toEqual(['date', 'start', 'end']);
	});

	it('rejects a past date', () => {
		expect(fields({ ...valid, date: '2000-01-01' })).toEqual(['date']);
	});

	it('rejects an end time that is not after the start', () => {
		expect(fields({ ...valid, end: '08:00' })).toEqual(['end']);
	});
});
