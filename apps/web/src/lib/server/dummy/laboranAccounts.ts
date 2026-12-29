// New laboratory accounts made by the Programer TB. Synthetic only, kept in memory.
import type { LaboranForm } from '../../schemas/account.ts';
import { DEMO_ACCOUNTS } from './accounts.ts';
import { PROFILES } from './profiles.ts';
import { findAccount } from './session.ts';
import { createRandomPassword } from './staffAccounts.ts';

// Returns nothing when the username is taken
export function addLaboran(data: LaboranForm, facility: string) {
	if (findAccount(data.username)) return;

	const count = DEMO_ACCOUNTS.filter((item) => item.role === 'laboran').length;
	const id = `LAB-${String(count + 1).padStart(3, '0')}`;
	PROFILES[data.username] = { id, fullName: data.name, facility };
	DEMO_ACCOUNTS.push({
		username: data.username,
		name: data.name,
		role: 'laboran',
		email: data.email,
		password: ''
	});

	// The account gets its first password right away
	return { id, password: createRandomPassword(id) ?? '' };
}
