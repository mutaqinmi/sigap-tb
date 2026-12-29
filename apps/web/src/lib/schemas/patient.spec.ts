import { describe, expect, it } from 'vitest';
import { patientSchema } from './patient.ts';

const valid = {
	nik: '9900000000000009',
	name: 'Pasien Uji',
	sex: 'Perempuan',
	birthDate: '1990-01-01',
	phone: '',
	email: ''
};

describe('patientSchema', () => {
	it('accepts a patient without phone and email', () => {
		expect(patientSchema.safeParse(valid).success).toBe(true);
	});

	it('rejects a NIK that is not 16 digits', () => {
		expect(patientSchema.safeParse({ ...valid, nik: '32700011991303' }).success).toBe(false);
	});

	it('requires sex and birth date', () => {
		const result = patientSchema.safeParse({ ...valid, sex: '', birthDate: '' });
		expect(result.error?.issues.map((issue) => issue.path[0])).toEqual(['sex', 'birthDate']);
	});

	it('rejects a malformed phone number or email', () => {
		expect(patientSchema.safeParse({ ...valid, phone: '12345' }).success).toBe(false);
		expect(patientSchema.safeParse({ ...valid, email: 'bukan-email' }).success).toBe(false);
	});
});
