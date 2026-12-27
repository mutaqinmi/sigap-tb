import { getHealthData } from './patientHealth.ts';
import { hasUnread } from './patientNotifications.ts';
import { PROFILES } from './profiles.ts';

// Synthetic data only. Changes live in memory until the server restarts.
const takenOn = new Map<string, string>();

// Date in the facility's time zone, so the reminder resets at local midnight
const today = () =>
	new Intl.DateTimeFormat('sv-SE', { dateStyle: 'short', timeZone: 'Asia/Jakarta' }).format(
		Date.now()
	);

export const patientHome = (username: string) => ({
	name: PROFILES[username].fullName,
	diagnosis: 'TB Paru',
	hasUnread: hasUnread(username),
	hasHealthData: getHealthData(username) !== null,
	medication: {
		name: 'OAT Combo 3 Tablet',
		time: '07.00',
		taken: takenOn.get(username) === today()
	},
	visits: [
		{ title: 'Ambil obat TBC', date: '5 Desember 2026', done: true },
		{ title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
	]
});

export function markTaken(username: string): void {
	takenOn.set(username, today());
}
