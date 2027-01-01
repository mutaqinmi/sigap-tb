import { describe, it, expect } from 'vitest';
import { assayFields } from './result.ts';
describe('specimen result payload', () => {
	const findings = { quantity: 'trace', rifampicin: 'terdeteksi' } as const;
	for (const outcome of ['invalid', 'error', 'no_result'] as const) {
		it('preserves ' + outcome + ' for retry', () => {
			expect(assayFields({ outcome, ...findings }, true)).toEqual({
				result: 'invalid',
				technical_outcome: outcome,
				mycobacterium_tuberculosis_indication: 'tidak valid',
				quantity: null,
				rifampicin_resistance: null
			});
		});
	}
	it('omits stale TCM fields when negative or using microscopy', () => {
		expect(assayFields({ outcome: 'negatif', ...findings }, true)).toMatchObject({
			result: 'negatif',
			quantity: null,
			rifampicin_resistance: null
		});
		expect(assayFields({ outcome: 'positif', ...findings }, false)).toMatchObject({
			result: 'positif',
			quantity: null,
			rifampicin_resistance: null
		});
	});
	it('keeps trace and rifampicin results', () => {
		expect(assayFields({ outcome: 'positif', ...findings }, true)).toMatchObject({
			result: 'rif_resisten',
			quantity: 'trace'
		});
		expect(
			assayFields({ outcome: 'positif', quantity: 'trace', rifampicin: '' }, true).result
		).toBe('trace');
	});
});
