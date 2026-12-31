import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { readApi } from './read.ts';
import type { Schema } from '#lib/api.ts';
import { hasUnread } from './dashboard.ts';

export function patients(user: SessionUser) {
	return queryOptions({
		queryKey: ['patients', user.id],
		queryFn: async ({ signal }) => {
			const unread = await hasUnread(signal);
			const patients: Schema['PatientListItem'][] = [];
			for (;;) {
				const batch = await readApi(
					signal,
					'/api/v1/patients',
					'?limit=100&offset=' + patients.length
				);
				patients.push(...batch);
				if (batch.length < 100) break;
			}
			return {
				header: { name: user.full_name, facility: user.facility_name ?? '—', hasUnread: unread },
				patients: patients.map((patient) => ({
					id: patient.id,
					code: patient.code,
					record: patient.medical_record_number ?? patient.code,
					name: patient.name,
					sex:
						patient.gender === 'L'
							? 'Laki-laki'
							: patient.gender === 'P'
								? 'Perempuan'
								: 'Tidak diketahui',
					stage: patient.stage,
					hasResult: patient.has_result
				}))
			};
		}
	});
}
