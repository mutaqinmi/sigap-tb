import { fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import type { Actions, PageServerLoad } from './$types';
import { ageOf, findPatient } from '#lib/server/dummy/patients.ts';

export const load: PageServerLoad = ({ cookies, params }) => {
	const specimen = requireSpecimen(cookies, params.patient, params.category);
	// A draft only exists once the laboran has filled in the result
	if (!specimen.result) {
		redirect(303, resolve('/(app)/sampel/[patient]/[category]', params));
	}

	const patient = findPatient(specimen.nik);

	return {
		specimen: { ...specimen },
		result: { ...specimen.result },
		patient: patient && { name: patient.name, age: ageOf(patient) }
	};
};

export const actions: Actions = {
	// Human approval: nothing is sent before the laboran signs the draft
	approve: ({ cookies, params }) => {
		const specimen = requireSpecimen(cookies, params.patient, params.category);
		if (specimen.status !== 'diuji' || !specimen.result) {
			return fail(409, { message: 'Draf ini sudah dikirim atau belum lengkap.' });
		}

		specimen.result.approvedAt = Date.now();
		specimen.status = 'selesai';
		return { sent: true };
	}
};
