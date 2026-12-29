import { error } from '@sveltejs/kit';
import {
	examinationsOf,
	markIndicated,
	medicationsOf,
	patientDetail,
	releasedResults,
	visitsOf
} from '#lib/server/dummy/patientRecords.ts';
import { ageOf } from '#lib/server/dummy/patients.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

function find(code: string) {
	const patient = patientDetail(code);
	if (!patient) error(404, 'Pasien tidak ditemukan');
	return patient;
}

export const load: PageServerLoad = async ({ params, parent }) => {
	requireStaff((await parent()).user);
	const patient = find(params.code);

	return {
		patient: {
			...patient,
			age: ageOf(patient),
			hasResult: releasedResults(patient.code).length > 0
		},
		examinations: examinationsOf(patient.code),
		medications: medicationsOf(patient.code),
		visits: visitsOf(patient.code)
	};
};

export const actions: Actions = {
	indicate: ({ cookies, params }) => {
		requireStaff(getSessionUser(cookies));
		markIndicated(find(params.code).code);
	}
};
