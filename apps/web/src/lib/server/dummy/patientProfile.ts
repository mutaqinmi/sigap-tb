import { patientHome } from './patientHome.ts';
import { PROFILES } from './profiles.ts';
import { findAccount } from './session.ts';

// Synthetic data only. The NIK and phone number are deliberately fake.
export function patientProfile(username: string) {
	const profile = PROFILES[username];

	return {
		name: profile.fullName,
		diagnosis: patientHome(username).diagnosis,
		rows: [
			{ label: 'ID Pengguna', value: profile.id },
			{ label: 'NIK', value: '0000000000000000' },
			{ label: 'Jenis Kelamin', value: 'Laki-laki' },
			{ label: 'Tanggal Lahir', value: '18 Februari 1994' },
			{ label: 'No HP', value: '081234567890' },
			{ label: 'Email', value: findAccount(username)?.email ?? '-' }
		]
	};
}
