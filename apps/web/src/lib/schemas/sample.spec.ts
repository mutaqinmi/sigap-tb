import { describe, expect, it } from 'vitest';
import { methodOf } from '#lib/sampleForm.ts';
import { sampleSchema, STEP_SCHEMAS } from '#lib/schemas/sample.ts';

const lab = {
	period: 'awal',
	evaluation_month: '',
	category: 'pagi',
	date: '2026-01-01',
	time: '08:00',
	storage: 'room',
	facility: 'Faskes Contoh',
	notes: ''
};

const paths = (result: { error?: { issues: { path: PropertyKey[] }[] } }) =>
	result.error?.issues.map((issue) => String(issue.path[0])) ?? [];

describe('new sample form', () => {
	it('derives the test method from the examination period', () => {
		expect(methodOf('awal')).toBe('TCM');
		expect(methodOf('bulan_2')).toBe('Mikroskopis');
		expect(methodOf('tambahan')).toBe('Mikroskopis');
		expect(methodOf('')).toBe('');
	});

	it('asks the month only for an extra evaluation', () => {
		expect(STEP_SCHEMAS[2].safeParse(lab).success).toBe(true);
		const extra = { ...lab, period: 'tambahan' };
		expect(paths(STEP_SCHEMAS[2].safeParse(extra))).toEqual(['evaluation_month']);
		expect(STEP_SCHEMAS[2].safeParse({ ...extra, evaluation_month: '6' }).success).toBe(true);
	});

	it('reports every empty field at once', () => {
		const empty = STEP_SCHEMAS[0].safeParse({ nik: '', phone: '' });
		expect(paths(empty)).toContain('nik');
		expect(paths(empty)).toContain('phone');
		expect(sampleSchema.safeParse({}).success).toBe(false);
	});
});
