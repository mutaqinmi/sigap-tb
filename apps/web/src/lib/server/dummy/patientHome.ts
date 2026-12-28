import { getHealthData } from './patientHealth.ts';
import { hasUnread } from './patientNotifications.ts';
import { PROFILES } from './profiles.ts';

// Synthetic data only. Changes live in memory until the server restarts.
type Intake = { date: string; time: string; byCompanion: boolean };
const intakes = new Map<string, Intake>();

// Date in the facility's time zone, so the reminder resets at local midnight
const today = () =>
	new Intl.DateTimeFormat('sv-SE', { dateStyle: 'short', timeZone: 'Asia/Jakarta' }).format(
		Date.now()
	);

const clock = () =>
	new Intl.DateTimeFormat('id-ID', { timeStyle: 'short', timeZone: 'Asia/Jakarta' }).format(
		Date.now()
	);

function medication(username: string) {
	const intake = intakes.get(username);
	const taken = intake?.date === today();

	return {
		name: 'OAT Combo 3 Tablet',
		time: '07.00',
		taken,
		companionTime: taken && intake.byCompanion ? intake.time : null
	};
}

export const patientHome = (username: string) => ({
	name: PROFILES[username].fullName,
	diagnosis: 'TB Paru',
	hasUnread: hasUnread(username),
	hasHealthData: getHealthData(username) !== null,
	medication: medication(username),
	visits: [
		{ title: 'Ambil obat TBC', date: '5 Desember 2026', done: true },
		{ title: 'Evaluasi Pengobatan TB', date: '5 Januari 2027', done: false }
	]
});

export function markTaken(username: string, byCompanion: boolean): void {
	// The first confirmation of the day is the record
	if (intakes.get(username)?.date === today()) return;
	intakes.set(username, { date: today(), time: clock(), byCompanion });
}
