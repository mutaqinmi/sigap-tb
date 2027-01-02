import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { labList } from './lab.ts';
import { todayJakarta } from '#lib/schemas/schedule.ts';
export function labHome(user: SessionUser) {
	return queryOptions({
		queryKey: ['dashboard', user.id],
		queryFn: async ({ client }) => {
			const { specimens, labUnread } = await client.query({ ...labList(user), staleTime: 0 });
			const day = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Jakarta' });
			const scans = specimens
				.filter(
					(s) =>
						!s.outgoing && s.receivedAt && day.format(new Date(s.receivedAt)) === todayJakarta()
				)
				.sort((a, b) => Date.parse(b.receivedAt!) - Date.parse(a.receivedAt!));
			return {
				scans,
				labUnread,
				lab: { name: user.full_name, facility: user.facility_name ?? '—' }
			};
		}
	});
}
