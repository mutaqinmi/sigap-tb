import { nowJakarta, todayJakarta } from '#lib/schemas/schedule.ts';
import { addDays, sessionsOn } from './dummy/clinicSchedules.ts';
import { pendingRequestCount } from './dummy/scheduleRequests.ts';
import { staffHeader } from './staff.ts';

// Anything that is not a real date falls back to today
const validDate = (value: string | null) =>
	value &&
	/^\d{4}-\d{2}-\d{2}$/.test(value) &&
	!Number.isNaN(Date.parse(value)) &&
	addDays(value, 0) === value
		? value
		: todayJakarta();

export function staffSchedule(username: string, requested: string | null) {
	const today = todayJakarta();
	const now = nowJakarta();
	const date = validDate(requested);

	return {
		header: staffHeader(username),
		date,
		today,
		requests: pendingRequestCount(),
		days: [-1, 0, 1].map((offset) => addDays(date, offset)),
		sessions: sessionsOn(date).map((session) => ({
			...session,
			done: date < today || (date === today && session.end <= now)
		}))
	};
}
