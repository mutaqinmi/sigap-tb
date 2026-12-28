import { describe, expect, it } from 'vitest';
import { markTaken, patientHome } from './patientHome.ts';

describe('markTaken', () => {
	it('records that a companion confirmed, and keeps the first confirmation', () => {
		markTaken('pasien', true);
		markTaken('pasien', false);

		const { taken, companionTime } = patientHome('pasien').medication;
		expect(taken).toBe(true);
		expect(companionTime).toMatch(/^\d{2}\.\d{2}$/);
	});
});
