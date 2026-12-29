// TB clinic sessions of the facility. Synthetic only, kept in memory.
import { todayJakarta } from '../../schemas/schedule.ts';
import { todayAppointments } from './appointments.ts';

export type Session = {
	date: string;
	start: string;
	end: string;
	quota: number;
	filled: number;
};

export const addDays = (date: string, days: number) =>
	new Date(Date.parse(date) + days * 86_400_000).toISOString().slice(0, 10);

const SESSIONS: Session[] = [
	// Today matches the queue shown on the home screen
	{
		date: todayJakarta(),
		start: '08:00',
		end: '12:00',
		quota: 8,
		filled: todayAppointments().length
	},
	{ date: addDays(todayJakarta(), 1), start: '08:00', end: '11:30', quota: 8, filled: 3 }
];

export const sessionsOn = (date: string) =>
	SESSIONS.filter((session) => session.date === date).sort((a, b) =>
		a.start.localeCompare(b.start)
	);

// Returns false when the time overlaps a session on the same day
export function addSession(session: Omit<Session, 'filled'>): boolean {
	const clash = sessionsOn(session.date).some(
		(other) => session.start < other.end && other.start < session.end
	);
	if (clash) return false;

	SESSIONS.push({ ...session, filled: 0 });
	return true;
}
