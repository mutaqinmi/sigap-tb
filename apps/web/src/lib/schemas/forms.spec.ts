import { describe, expect, it } from 'vitest';
import { laboranSchema } from './account.ts';
import { medicationSchema } from './medication.ts';

const fields = (result: { error?: { issues: { path: PropertyKey[] }[] } }) =>
	result.error?.issues.map((issue) => issue.path[0]) ?? [];

describe('medicationSchema', () => {
	it('requires every field', () => {
		expect(fields(medicationSchema.safeParse({}))).toEqual(['name', 'tablets', 'time']);
	});
});

describe('laboranSchema', () => {
	it('lowercases the username and rejects a bad email', () => {
		const valid = { name: 'Rani Contoh', username: 'Rani01', email: 'rani@example.com' };
		expect(laboranSchema.parse(valid).username).toBe('rani01');
		expect(fields(laboranSchema.safeParse({ ...valid, email: 'rani' }))).toEqual(['email']);
	});
});
