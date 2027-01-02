import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { error } from '@sveltejs/kit';
import { readApi } from './read.ts';
import { hasUnread, visitView } from './dashboard.ts';
import { medications } from './medication.ts';

export function patientHome(user: SessionUser) {
	return queryOptions({
		staleTime: 0,
		refetchInterval: 30000,
		queryKey: ['dashboard', user.id],
		queryFn: async ({ signal }) => {
			const [home, unread, items] = await Promise.all([
				readApi(signal, '/api/v1/dashboard'),
				hasUnread(signal),
				medications(signal)
			]);
			if (home.role !== 'pasien') error(403);
			return {
				user,
				diagnosis: user.facility_name ?? 'Pasien',
				hasUnread: unread,
				hasHealthData: home.has_screening,
				linked: !!home.patient_id,
				medications: items,
				visits: home.appointments.map(visitView)
			};
		}
	});
}
