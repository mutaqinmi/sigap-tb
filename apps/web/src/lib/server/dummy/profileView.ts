import type { Role } from '#lib/roles.ts';
import { ROLE_LABELS } from '#lib/roles.ts';
import { PROFILES } from './profiles.ts';
import { findAccount } from './session.ts';

export type ProfileLink = 'health' | 'access' | 'password';

// Which menu rows each role gets on the profile screen
const LINKS: Record<Role, ProfileLink[]> = {
	laboran: ['password'],
	programer: ['access', 'password'],
	pasien: ['health', 'password']
};

// Built on the server, so a role never receives fields that belong to another one.
// Synthetic data only; the NIK and phone numbers are deliberately fake.
export function profileView(username: string, companion = false) {
	const account = findAccount(username);
	if (!account) return null;

	const profile = PROFILES[username];
	const id = { label: 'ID Pengguna', value: profile.id };
	const email = { label: 'Email', value: account.email ?? '-' };
	const phone = { label: 'No HP', value: '081234567890' };
	const facility = { label: 'Faskes', value: profile.facility ?? '-' };

	const rows: Record<Role, { label: string; value: string }[]> = {
		laboran: [id, email, phone, facility],
		programer: [id, email, phone, facility],
		pasien: [
			id,
			{ label: 'NIK', value: '0000000000000000' },
			{ label: 'Jenis Kelamin', value: 'Laki-laki' },
			{ label: 'Tanggal Lahir', value: '18 Februari 1994' },
			phone,
			email
		]
	};

	return {
		name: profile.fullName,
		subtitle: account.role === 'pasien' ? 'TB Paru' : ROLE_LABELS[account.role],
		rows: rows[account.role],
		// A companion shares the patient account but must not be able to lock the patient out
		links: LINKS[account.role].filter((link) => !(companion && link === 'password'))
	};
}
