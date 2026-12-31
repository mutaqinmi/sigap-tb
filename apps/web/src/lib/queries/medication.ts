import { readApi } from './read.ts';

export async function medications(signal: AbortSignal) {
	const { date, reminders } = await readApi(signal, '/api/v1/reminders/me');
	return reminders
		.filter((r) => r.reminder_date === date)
		.map((r) => ({
			id: r.schedule_id,
			date,
			name: [r.medication_name, r.dose].filter(Boolean).join(' · '),
			time: r.intake_time.slice(0, 5) + ' WIB',
			status: r.status,
			companionTime: null
		}));
}
