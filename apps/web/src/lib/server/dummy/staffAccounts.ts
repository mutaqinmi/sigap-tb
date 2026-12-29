// Accounts the Programer TB looks after: patients and laboratory staff. Synthetic only.
import { randomInt } from 'node:crypto';
import { RESET_REQUESTS } from './passwordReset.ts';
import { patientDetail } from './patientRecords.ts';
import { PATIENTS } from './patients.ts';
import { PROFILES } from './profiles.ts';
import { DEMO_ACCOUNTS } from './accounts.ts';
import { findAccount } from './session.ts';

export type ManagedAccount = {
	id: string;
	name: string;
	kind: 'pasien' | 'laboran';
	requested: boolean;
};

// Only this patient has a login in the demo; the others exist as records
const PATIENT_LOGINS: Record<string, string> = { 'P-0712A': 'pasien' };

const requested = (username: string | undefined) =>
	Boolean(username && RESET_REQUESTS.has(username));

export function managedAccounts() {
	const patients = PATIENTS.map(({ code, name }): ManagedAccount => ({
		id: code,
		name,
		kind: 'pasien',
		requested: requested(PATIENT_LOGINS[code])
	}));
	const laboran = DEMO_ACCOUNTS.filter((item) => item.role === 'laboran').map(
		({ username }): ManagedAccount => ({
			id: PROFILES[username].id,
			name: PROFILES[username].fullName,
			kind: 'laboran',
			requested: requested(username)
		})
	);

	// Accounts waiting for a new password come first
	return [...patients, ...laboran].sort((a, b) => Number(b.requested) - Number(a.requested));
}

const date = (value: string) =>
	new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(value));

export function accountDetail(id: string) {
	const account = managedAccounts().find((item) => item.id === id);
	if (!account) return null;

	const rows = [{ label: 'ID Pengguna', value: account.id }];
	const patient = account.kind === 'pasien' ? patientDetail(id) : undefined;

	if (patient) {
		rows.push(
			{ label: 'NIK', value: patient.nik },
			{ label: 'Jenis Kelamin', value: patient.sex },
			{ label: 'Tanggal Lahir', value: date(patient.birthDate) },
			{ label: 'No HP', value: patient.phone ?? '-' },
			{ label: 'Email', value: patient.email ?? '-' }
		);
	} else {
		const username = loginOf(id) ?? '';
		rows.push(
			{ label: 'Email', value: findAccount(username)?.email ?? '-' },
			{ label: 'Faskes', value: PROFILES[username]?.facility ?? '-' }
		);
	}

	return { ...account, rows };
}

// Never returns a Programer TB login, so this screen cannot reset one
const loginOf = (id: string) =>
	PATIENT_LOGINS[id] ??
	DEMO_ACCOUNTS.find((item) => item.role === 'laboran' && PROFILES[item.username]?.id === id)
		?.username;

// Without look-alike characters, because the password is copied by hand
const ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789';

export function createRandomPassword(id: string) {
	if (!accountDetail(id)) return null;

	const password = Array.from({ length: 10 }, () => ALPHABET[randomInt(ALPHABET.length)]).join('');
	const username = loginOf(id);
	const account = username ? findAccount(username) : undefined;
	if (account) {
		account.password = password;
		RESET_REQUESTS.delete(account.username);
	}

	return password;
}
