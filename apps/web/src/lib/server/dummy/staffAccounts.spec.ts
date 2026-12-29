import { describe, expect, it } from 'vitest';
import { RESET_REQUESTS } from './passwordReset.ts';
import { findAccount } from './session.ts';
import { createRandomPassword, managedAccounts } from './staffAccounts.ts';

describe('createRandomPassword', () => {
	it('replaces the password and clears the reset request', () => {
		RESET_REQUESTS.add('laboran');
		expect(managedAccounts()[0]).toMatchObject({ id: 'LAB-001', requested: true });

		const password = createRandomPassword('LAB-001');

		expect(password).toHaveLength(10);
		expect(findAccount('laboran')?.password).toBe(password);
		expect(RESET_REQUESTS.has('laboran')).toBe(false);
	});

	it('cannot reset a Programer TB account', () => {
		expect(createRandomPassword('PTB-001')).toBeNull();
	});
});
