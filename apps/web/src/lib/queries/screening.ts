import { error } from '@sveltejs/kit';
import { queryOptions } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import type { SessionUser } from '#lib/roles.ts';
import {
	HISTORY,
	LAST_TAKEN,
	COMPLAINTS,
	cleanHealthData,
	type HealthData
} from '#lib/schemas/healthData.ts';
import { readApi } from './read.ts';
import { useWrite } from './mutations.ts';
const histories = ['never', 'completed', 'interrupted', 'ongoing'] as const;
const periods = ['lt_5_years', 'gte_5_years', 'unknown'] as const;
const symptoms = [
	'none',
	'cough_2_weeks',
	'hemoptysis',
	'fever',
	'night_sweats',
	'weight_loss',
	'shortness_of_breath',
	'other'
];
function patientId(user: App.Locals['user']) {
	if (user?.role !== 'pasien' || user.patient_ids.length !== 1)
		error(403, 'Hubungi fasilitas kesehatan untuk menautkan akun pasien.');
	return user.patient_ids[0];
}

export function screening(user: SessionUser) {
	return queryOptions({
		queryKey: ['screening', user.id, ...user.patient_ids],
		queryFn: async ({ signal }) => {
			const id = patientId(user);
			const [latest] = await readApi(
				signal,
				'/api/v1/patients/{patient_id}/screenings',
				'?limit=1',
				{
					patient_id: id
				}
			);
			const saved = screeningAnswers(latest);
			return {
				saved,
				byCompanion: latest?.reported_role === 'pendamping',
				id
			};
		}
	});
}
export function useScreening() {
	return useWrite(
		async ({ id, answers }: { id: string; answers: HealthData }) => {
			const body = screeningPayload(answers);
			await api.post('/screenings', body, { params: { patient_id: id } });
		},
		'screening',
		'dashboard'
	);
}

export function screeningPayload(answers: HealthData) {
	const data = cleanHealthData(answers);
	const status = histories[HISTORY.findIndex((v) => v === data.history)];
	const body: Schema['PatientScreeningCreate'] = {
		previous_treatment_status: status,
		previous_tb_treatment: status === 'never' ? 'tidak' : 'ya',
		last_treatment_period: periods[LAST_TAKEN.findIndex((v) => v === data.lastTaken)] ?? null,
		symptoms: [symptoms[COMPLAINTS.findIndex((v) => v === data.complaint)]],
		other_symptom: data.other || null,
		diabetes_mellitus: 'tidak_diketahui',
		hiv_status: 'tidak_diketahui',
		passive_smoking: 'tidak_diketahui',
		smoking: 'tidak_diketahui'
	};

	return body;
}

export function screeningAnswers(latest?: Schema['PatientScreeningRead']) {
	return latest
		? {
				history: HISTORY[histories.findIndex((v) => v === latest.previous_treatment_status)] ?? '',
				lastTaken: LAST_TAKEN[periods.findIndex((v) => v === latest.last_treatment_period)] ?? '',
				complaint:
					latest.symptoms?.length === 1
						? (COMPLAINTS[symptoms.indexOf(latest.symptoms[0])] ?? '')
						: '',
				other: latest.other_symptom ?? ''
			}
		: null;
}
