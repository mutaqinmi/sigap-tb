import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { error } from '@sveltejs/kit';

import { readApi } from './read.ts';
import { hasUnread } from './dashboard.ts';

export function labHome(user: SessionUser) {
	return queryOptions({
		queryKey: ['dashboard', user.id],
		queryFn: async ({ signal }) => {
			const [home, labUnread] = await Promise.all([
				readApi(signal, '/api/v1/dashboard'),
				hasUnread(signal)
			]);
			if (home.role !== 'laboran') error(403);
			const scans = await Promise.all(
				home.recent_receipts.map(async (specimen_id) => {
					const { id, qr_code, status } = await readApi(
						signal,
						'/api/v1/specimens/{specimen_id}',
						'',
						{ specimen_id }
					);
					return { id, code: qr_code, status };
				})
			);
			return {
				scans,
				lab: { name: user.full_name, facility: user.facility_name ?? '—' },
				labUnread
			};
		}
	});
}
