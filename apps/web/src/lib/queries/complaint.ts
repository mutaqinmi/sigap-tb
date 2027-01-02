import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';

import { readApi } from './read.ts';

export function complaint(user: SessionUser, params: { id: string }) {
	return queryOptions({
		queryKey: ['complaints', user.id, params.id],
		staleTime: 0,
		queryFn: async ({ signal }) => {
			const r = await readApi(signal, '/api/v1/complaints/{complaint_id}', '', {
				complaint_id: params.id
			});
			return {
				review: r.agent_review,
				guidelineStatus: r.guideline_status,
				related: r.related_guidelines ?? [],
				stage: r.patient_stage,
				complaint: {
					byCompanion: r.reported_role === 'pendamping',
					name: r.patient_name ?? 'Pasien',
					patientId: r.patient_id,
					detail: r.content,
					intake: r.intake,
					patientCode: r.patient_code,
					decision: r.next_action ?? r.triage_level ?? undefined,
					urgent: r.triage_level === 'darurat'
				}
			};
		},
		refetchInterval: (query) => (query.state.data?.review?.status === 'queued' ? 10000 : false)
	});
}
