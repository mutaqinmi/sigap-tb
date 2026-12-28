import { describe, expect, it } from 'vitest';
import { groupByPatient, periodLabel, type Specimen } from '#lib/specimens.ts';

const sample = (id: string, patientCode: string, rest: Partial<Specimen> = {}): Specimen => ({
	id,
	code: id,
	patientCode,
	nik: patientCode,
	category: 'pagi',
	status: 'dikumpulkan',
	period: 'awal',
	...rest
});

describe('specimen periods', () => {
	it('names the month of an extra evaluation', () => {
		expect(periodLabel({ period: 'tambahan', evaluationMonth: 8 })).toBe(
			'Evaluasi tambahan bulan ke-8'
		);
	});

	it('groups by patient with the latest period first', () => {
		const [first, second] = groupByPatient([
			sample('a', 'P-1'),
			sample('b', 'P-2'),
			sample('c', 'P-1', { period: 'tambahan', evaluationMonth: 8 }),
			sample('d', 'P-1', { period: 'bulan_5' }),
			sample('e', 'P-1', { category: 'sewaktu' })
		]);

		expect(first.total).toBe(4);
		expect(first.periods.map((period) => period.samples.map((item) => item.id))).toEqual([
			['c'],
			['d'],
			['a', 'e']
		]);
		expect(second.patientCode).toBe('P-2');
	});
});
