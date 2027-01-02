import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { readApi } from './read.ts';
import { hasUnread } from './dashboard.ts';
import type { Schema } from '#lib/api.ts';

export function complaints(user: SessionUser) {
	return queryOptions({
		queryKey: ['complaints', user.id],
		queryFn: async ({ signal }) => {
			const unread = await hasUnread(signal);
			const items: Schema['ComplaintRead'][] = [];
			for (;;) {
				const batch = await readApi(
					signal,
					'/api/v1/complaints',
					'?limit=100&offset=' + items.length
				);
				items.push(...batch);
				if (batch.length < 100) break;
			}
			return {
				header: { name: user.full_name, facility: user.facility_name ?? '—', hasUnread: unread },
				complaints: items.map((r) => ({
					id: r.id,
					byCompanion: r.reported_role === 'pendamping',
					name: r.patient_name ?? 'Pasien',
					summary: r.intake?.summary ?? r.content,
					decision: r.next_action ?? r.triage_level ?? undefined,
					urgent: r.triage_level === 'darurat',
					time: new Date(r.created_at).toLocaleString('id-ID', {
						dateStyle: 'medium',
						timeStyle: 'short',
						timeZone: 'Asia/Jakarta'
					})
				}))
			};
		}
	});
}
