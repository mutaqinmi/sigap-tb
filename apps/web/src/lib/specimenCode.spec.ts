import { describe, expect, it } from 'vitest';
import { parseSpecimenQr, specimenQrText } from '#lib/qr.ts';
import { specimenCodeSchema } from '#lib/schemas/specimen.ts';
import { createSpecimenCode, SPECIMEN_CODE } from '#lib/specimenCode.ts';

describe('specimen code', () => {
	it('starts with the sample category', () => {
		expect(createSpecimenCode('pagi')).toMatch(/^PG-/);
		expect(createSpecimenCode('sewaktu')).toMatch(/^SW-/);
		expect(createSpecimenCode('pagi')).toMatch(SPECIMEN_CODE);
	});

	it('survives a round trip through the QR text', () => {
		expect(parseSpecimenQr(specimenQrText('SW-7K3Q9D'))).toBe('SW-7K3Q9D');
		expect(parseSpecimenQr('SW-7K3Q9D')).toBeNull();
		expect(parseSpecimenQr('SIGAP-TB:PAGI:P-0712A')).toBeNull();
	});

	it('accepts typed codes in lower case and rejects the rest', () => {
		expect(specimenCodeSchema.parse({ code: ' pg-4m8t2x ' }).code).toBe('PG-4M8T2X');
		expect(specimenCodeSchema.safeParse({ code: '' }).success).toBe(false);
		expect(specimenCodeSchema.safeParse({ code: 'P-0712A' }).success).toBe(false);
	});
});
