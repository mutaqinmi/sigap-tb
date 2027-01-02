import { queryOptions } from '@tanstack/svelte-query';
import type { SessionUser } from '#lib/roles.ts';
import { readApi } from './read.ts';
import type { Schema } from '#lib/api.ts';
import { visitView } from './dashboard.ts';

export function patient(user: SessionUser, params: { code: string }) {
	return queryOptions({
		staleTime: 0,
		refetchInterval: 30000,
		queryKey: ['patients', user.id, params.code],
		queryFn: async ({ signal }) => {
			const patient_id = params.code;
			const patient = await readApi(signal, '/api/v1/patients/{patient_id}', '', { patient_id });
			const indicated = patient.stage === 'terindikasi';
			const schedule = indicated
				? await readApi(signal, '/api/v1/schedules/patients/{patient_id}', '', {
						patient_id
					})
				: { schedules: [], appointments: [] };
			const reports: Schema['ReportRead'][] = [];
			for (;;) {
				const batch = await readApi(
					signal,
					'/api/v1/reports',
					'?limit=100&patient_id=' + patient.id + '&offset=' + reports.length
				);
				reports.push(...batch);
				if (batch.length < 100) break;
			}
			return {
				patient: {
					id: patient.id,
					stage: patient.stage,
					code: patient.code,
					name: patient.name,
					nik: patient.national_id ?? '—',
					birthDate: patient.date_of_birth,
					sex: patient.gender === 'L' ? 'Laki-laki' : patient.gender === 'P' ? 'Perempuan' : '—',
					phone: patient.phone_number,
					email: patient.email,
					hasResult: reports.some((r) => r.status === 'final')
				},
				examinations: reports
					.filter((r) => indicated || r.status === 'submitted')
					.map((r) => ({
						key: r.id,
						title: (r.status === 'submitted' ? 'Tinjau · ' : '') + r.method + ' · ' + r.exam_date,
						available: true
					})),
				medications: schedule.schedules
					.filter((s) => s.is_active)
					.map((s) => ({
						id: s.id,
						name: s.medication_name,
						dose: s.dose ?? '—',
						time: s.start_date + ' · ' + s.intake_time.slice(0, 5) + ' WIB'
					})),
				visits: schedule.appointments.filter((v) => v.status !== 'cancelled').map(visitView)
			};
		}
	});
}
