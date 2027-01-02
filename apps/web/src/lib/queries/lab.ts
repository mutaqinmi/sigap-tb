import axios from 'axios';
import { queryOptions } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import type { SessionUser } from '#lib/roles.ts';
import { hasUnread } from './dashboard.ts';
import { allPages, readApi } from './read.ts';
import { useWrite } from './mutations.ts';
import { specimen } from './checkSpecimen.ts';
import { type SpecimenPeriod } from '#lib/specimens.ts';

export function labFacilities(user: SessionUser) {
	return queryOptions({
		queryKey: ['facilities', user.id],
		queryFn: ({ signal }) => allPages((q) => readApi(signal, '/api/v1/facilities', q))
	});
}

export function tracking(user: SessionUser, code: string) {
	return queryOptions({
		queryKey: ['specimens', user.id, 'tracking', code],
		refetchInterval: 30000,
		queryFn: async ({ client, signal }) => {
			const item = await client.query({ ...specimen(user.id, code), staleTime: 0 });
			const [events, facilities] = await Promise.all([
				readApi(signal, '/api/v1/specimens/{specimen_id}/timeline', '', { specimen_id: item.id }),
				client.query(labFacilities(user)).catch(() => [])
			]);
			const outgoing =
				item.origin_cluster_id === user.cluster_id && item.examining_cluster_id !== user.cluster_id;
			const pending =
				outgoing && item.status === 'dikumpulkan'
					? (
							await Promise.all(
								['diusulkan', 'disetujui'].map((status) =>
									allPages((q) =>
										readApi(signal, '/api/v1/sample-batches', q + '&status=' + status)
									)
								)
							)
						)
							.flat()
							.find((batch) => batch.specimen_ids?.includes(item.id))
					: undefined;
			const at = (action: string) => events.find((e) => e.action === action)?.created_at;
			return {
				item,
				outgoing,
				pending,
				sender: facilities.find((f) => f.id === item.origin_cluster_id)?.name ?? '—',
				facility: facilities.find((f) => f.id === item.examining_cluster_id)?.name ?? '—',
				dispatched: at('dispatched'),
				moments: [
					at('dispatched') ?? item.collected_at,
					item.lab_received_at ?? at('received'),
					item.status === 'tidak_layak' ? at('eligibility_checked') : at('testing_started'),
					item.status === 'tidak_layak' ? at('recollection_requested') : at('report_final')
				]
			};
		}
	});
}

export function labPatients(user: SessionUser) {
	return queryOptions({
		queryKey: ['patients', user.id, 'lab'],
		queryFn: ({ signal }) => allPages((q) => readApi(signal, '/api/v1/patients', q))
	});
}
export const periods: Record<string, SpecimenPeriod> = {
	initial: 'awal',
	month_2: 'bulan_2',
	month_5: 'bulan_5',
	additional: 'tambahan'
};
export function labList(user: SessionUser) {
	return queryOptions({
		queryKey: ['specimens', user.id, 'list'],
		queryFn: async ({ signal, client }) => {
			const [rows, people, labUnread, reports, facilities] = await Promise.all([
				allPages((q) => readApi(signal, '/api/v1/specimens', q)),
				client.query(labPatients(user)),
				hasUnread(signal),
				allPages((q) => readApi(signal, '/api/v1/reports', q)),
				client.query(labFacilities(user))
			]);
			const names = new Map(facilities.map((f) => [f.id, f.name]));
			const byId = new Map(people.map((p) => [p.id, p]));
			const published = new Set(
				reports.filter((r) => r.status === 'final').map((r) => r.specimen_id)
			);
			const specimens = rows.map(({ specimen: s }) => {
				const person = byId.get(s.patient_id);
				return {
					id: s.id,
					code: s.qr_code,
					outgoing: s.examining_cluster_id !== user.cluster_id,
					sender: names.get(s.origin_cluster_id ?? '') ?? '—',
					receiver: names.get(s.examining_cluster_id ?? '') ?? '—',
					period: periods[s.examination_period ?? ''] ?? ('unknown' as const),
					patientCode: person?.code ?? s.qr_code,
					name: person?.name,
					category: s.category ?? ('unknown' as const),
					status: s.status,
					receivedAt: s.lab_received_at,
					collectedAt: Date.parse(s.collected_at),
					testMethod:
						s.test_method === 'tcm' ? 'TCM' : s.test_method === 'mikroskopis' ? 'Mikroskopis' : '—',
					published: published.has(s.id)
				};
			});
			return { labUnread, specimens };
		}
	});
}
export function labRecord(user: SessionUser, code: string) {
	return queryOptions({
		queryKey: ['specimens', user.id, 'record', code],
		queryFn: async ({ signal, client }) => {
			const item = await client.query({ ...specimen(user.id, code), staleTime: 0 });
			const params = { specimen_id: item.id };
			const [check, timeline, attempts, reports, facilities, patient] = await Promise.all([
				readApi(signal, '/api/v1/specimens/{specimen_id}/eligibility', '', params),
				readApi(signal, '/api/v1/specimens/{specimen_id}/timeline', '', params),
				readApi(signal, '/api/v1/test-results', '?specimen_id=' + item.id + '&limit=100'),
				allPages((q) => readApi(signal, '/api/v1/reports', q + '&patient_id=' + item.patient_id)),
				client.query(labFacilities(user)).catch(() => []),
				readApi(signal, '/api/v1/patients/{patient_id}', '', { patient_id: item.patient_id }).catch(
					(cause: unknown) => {
						if (axios.isAxiosError(cause) && cause.response?.status === 404) return null;
						throw cause;
					}
				)
			]);
			const facilityName = (id: string | null) =>
				facilities.find((f) => f.id === id)?.name ??
				(id && id === user.cluster_id ? user.facility_name : null) ??
				'—';
			const result = attempts.at(0);
			const attachments = result
				? await readApi(signal, '/api/v1/test-results/{result_id}/attachments', '', {
						result_id: result.id
					})
				: [];
			return {
				item: check.specimen,
				originFacility: facilityName(check.specimen.origin_cluster_id),
				examiningFacility: facilityName(check.specimen.examining_cluster_id),
				patient,
				patientCode: check.patient_code ?? patient?.code ?? item.qr_code,
				check,
				timeline,
				result,
				attachments,
				report: reports.find((r) => r.specimen_id === item.id)
			};
		}
	});
}
export function useRegisterSample() {
	return useWrite(
		async ({ body, key }: { body: Schema['SpecimenRegistrationCreate']; key: string }) => {
			const response = await api.post<Schema['SpecimenRegistrationRead']>(
				'/specimens/registration',
				body,
				{ headers: { 'Idempotency-Key': key } }
			);
			return response.data.specimens[0].qr_code;
		},
		'specimens',
		'dashboard',
		'screening',
		'patients'
	);
}
export type LabRecord = Awaited<
	ReturnType<Exclude<ReturnType<typeof labRecord>['queryFn'], undefined | symbol>>
>;
