import { queryOptions, useQueryClient } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import type { SessionUser } from '#lib/roles.ts';
import { todayJakarta, type ScheduleForm } from '#lib/schemas/schedule.ts';
import { hasUnread } from './dashboard.ts';
import { useWrite } from './mutations.ts';
import { readApi } from './read.ts';

const localDate = new Intl.DateTimeFormat('sv-SE', {
	dateStyle: 'short',
	timeZone: 'Asia/Jakarta'
});
const localTime = new Intl.DateTimeFormat('sv-SE', {
	timeStyle: 'short',
	timeZone: 'Asia/Jakarta'
});
const addDays = (date: string, count: number) =>
	new Date(Date.parse(date) + count * 86400000).toISOString().slice(0, 10);

async function sessions(signal: AbortSignal) {
	const sessions: Schema['SessionRead'][] = [];
	for (;;) {
		const batch = await readApi(
			signal,
			'/api/v1/clinic-sessions',
			'?limit=100&offset=' + sessions.length
		);
		sessions.push(...batch);
		if (batch.length < 100) break;
	}
	return sessions.filter((s) => s.status === 'open');
}

export function clinicDay(rows: Schema['SessionRead'][], requested: string | null) {
	const today = todayJakarta();
	const date =
		requested &&
		/^\d{4}-\d{2}-\d{2}$/.test(requested) &&
		Number.isFinite(Date.parse(requested)) &&
		addDays(requested, 0) === requested
			? requested
			: today;
	return {
		date,
		today,
		days: [-1, 0, 1].map((n) => addDays(date, n)),
		sessions: rows
			.filter((row) => localDate.format(Date.parse(row.starts_at)) === date)
			.map((row) => ({
				id: row.id,
				start: localTime.format(Date.parse(row.starts_at)),
				end: localTime.format(Date.parse(row.ends_at)),
				quota: row.quota,
				filled: row.reserved,
				done: Date.parse(row.ends_at) <= Date.now()
			}))
	};
}

export function clinicCalendar(user: SessionUser) {
	return queryOptions({
		queryKey: ['calendar', user.id],
		queryFn: async ({ signal }) => {
			const [rows, unread] = await Promise.all([sessions(signal), hasUnread(signal)]);
			return {
				rows,
				header: { name: user.full_name, facility: user.facility_name ?? '—', hasUnread: unread }
			};
		}
	});
}

export class SessionOverlap extends Error {}

export function useCreateSession() {
	const client = useQueryClient();
	return useWrite(
		async ({ user, form }: { user: SessionUser; form: ScheduleForm }) => {
			const body: Schema['SessionCreate'] = {
				starts_at: form.date + 'T' + form.start + ':00+07:00',
				ends_at: form.date + 'T' + form.end + ':00+07:00',
				quota: Number(form.quota)
			};
			const { rows } = await client.query({ ...clinicCalendar(user), staleTime: 0 });
			if (
				rows.some(
					(s) =>
						Date.parse(s.starts_at) < Date.parse(body.ends_at) &&
						Date.parse(body.starts_at) < Date.parse(s.ends_at)
				)
			)
				throw new SessionOverlap();
			await api.post('/clinic-sessions', body);
		},
		'calendar',
		'dashboard'
	);
}
