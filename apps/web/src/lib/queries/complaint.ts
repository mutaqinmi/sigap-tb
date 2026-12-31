import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';

import { readApi } from './read.ts';

export function complaint(user: SessionUser, params: { id: string }) {
	return queryOptions({
		queryKey: ['complaints', user.id, params.id],
		queryFn: async ({ signal }) => {
			const r = await readApi(signal, '/api/v1/complaints/{complaint_id}', '', {
				complaint_id: params.id
			});
			return {
				complaint: {
					name: r.patient_name ?? 'Pasien',
					patientId: r.patient_id,
					detail: r.content,
					decision: r.triage_level ?? undefined,
					urgent: r.triage_level === 'darurat'
				}
			};
		}
	});
}
