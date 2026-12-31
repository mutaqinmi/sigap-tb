import axios from 'axios';
import { queryOptions } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import type { SessionUser } from '#lib/roles.ts';
import { hasUnread } from './dashboard.ts';
import { allPages, readApi } from './read.ts';
import { useWrite } from './mutations.ts';
import { specimen } from './checkSpecimen.ts';
import { groupByPatient, type SpecimenPeriod } from '#lib/specimens.ts';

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
			const [rows, people, labUnread, reports] = await Promise.all([
				allPages((q) => readApi(signal, '/api/v1/specimens', q)),
				client.query(labPatients(user)),
				hasUnread(signal),
				allPages((q) => readApi(signal, '/api/v1/reports', q))
			]);
			const byId = new Map(people.map((p) => [p.id, p]));
			const published = new Set(
				reports.filter((r) => r.status === 'final').map((r) => r.specimen_id)
			);
			const specimens = rows.map(({ specimen: s }) => {
				const person = byId.get(s.patient_id);
				return {
					id: s.id,
					code: s.qr_code,
					period: periods[s.examination_period ?? ''] ?? ('unknown' as const),
					patientCode: person?.code ?? s.patient_id,
					name: person?.name,
					category: s.category ?? ('unknown' as const),
					status: s.status,
					collectedAt: Date.parse(s.collected_at),
					testMethod:
						s.test_method === 'tcm' ? 'TCM' : s.test_method === 'mikroskopis' ? 'Mikroskopis' : '—',
					published: published.has(s.id)
				};
			});
			const patients = groupByPatient(specimens).map((group) => ({
				...group,
				name: group.periods[0]?.samples[0]?.name
			}));
			return { labUnread, specimens, patients };
		}
	});
}
export function labRecord(user: SessionUser, code: string) {
	return queryOptions({
		queryKey: ['specimens', user.id, 'record', code],
		queryFn: async ({ signal, client }) => {
			const item = await client.query({ ...specimen(user.id, code), staleTime: 0 });
			const params = { specimen_id: item.id };
			const [check, timeline, attempts, reports, patient] = await Promise.all([
				readApi(signal, '/api/v1/specimens/{specimen_id}/eligibility', '', params),
				readApi(signal, '/api/v1/specimens/{specimen_id}/timeline', '', params),
				readApi(signal, '/api/v1/test-results', '?specimen_id=' + item.id + '&limit=100'),
				allPages((q) => readApi(signal, '/api/v1/reports', q + '&patient_id=' + item.patient_id)),
				readApi(signal, '/api/v1/patients/{patient_id}', '', { patient_id: item.patient_id }).catch(
					(cause: unknown) => {
						if (axios.isAxiosError(cause) && cause.response?.status === 404) return null;
						throw cause;
					}
				)
			]);
			const result = attempts.at(0);
			const attachments = result
				? await readApi(signal, '/api/v1/test-results/{result_id}/attachments', '', {
						result_id: result.id
					})
				: [];
			return {
				item: check.specimen,
				patientCode: patient?.code ?? item.patient_id,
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
		'screening'
	);
}
export type LabRecord = Awaited<
	ReturnType<Exclude<ReturnType<typeof labRecord>['queryFn'], undefined | symbol>>
>;
