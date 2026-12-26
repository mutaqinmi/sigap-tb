import { describe, expect, it } from 'vitest';
import { loginSchema, resetSchema } from './auth.ts';

describe('loginSchema', () => {
	it('rejects an empty username and password', () => {
		const result = loginSchema.safeParse({ username: '  ', password: '' });
		expect(result.error?.issues.map((issue) => issue.path[0])).toEqual(['username', 'password']);
	});
});

describe('resetSchema', () => {
	it('requires both passwords to match', () => {
		const result = resetSchema.safeParse({ password: 'rahasia123', confirm: 'rahasia124' });
		expect(result.error?.issues[0].path).toEqual(['confirm']);
	});
});
