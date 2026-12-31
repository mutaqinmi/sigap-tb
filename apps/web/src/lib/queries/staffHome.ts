import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { error } from '@sveltejs/kit';
import { readApi } from './read.ts';
import { hasUnread, visitView } from './dashboard.ts';

export function staffHome(user: SessionUser) {
	return queryOptions({
		queryKey: ['dashboard', user.id],
		queryFn: async ({ signal }) => {
			const [home, unread] = await Promise.all([
				readApi(signal, '/api/v1/dashboard'),
				hasUnread(signal)
			]);
			if (home.role !== 'programer') error(403);
			return {
				header: { name: user.full_name, facility: user.facility_name ?? '—', hasUnread: unread },
				patientCount: home.patients,
				complaintCount: home.pending_complaints,
				appointments: home.today_appointments.map((item) => {
					const { id, title, time, done } = visitView(item);
					return {
						id,
						patientId: item.patient_id,
						patientCode: item.patient_code,
						name: item.patient_name,
						time,
						purpose: title,
						done
					};
				})
			};
		}
	});
}
