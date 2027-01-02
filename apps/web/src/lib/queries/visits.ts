import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { readApi } from './read.ts';
import { visitView } from './dashboard.ts';

export function visits(user: SessionUser) {
	return queryOptions({
		staleTime: 0,
		refetchInterval: 30000,
		queryKey: ['visits', user.id],
		queryFn: async ({ signal }) => {
			const { patients } = await readApi(signal, '/api/v1/schedules/me');
			return {
				visits: patients
					.flatMap((p) => p.appointments)
					.filter((v) => v.status !== 'cancelled')
					.map(visitView)
			};
		}
	});
}
