import { fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { needsCheck, type SpecimenStatus } from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies, params }) => {
	const specimen = requireSpecimen(cookies, params.patient, params.category);
	// The design shows this screen only after the eligibility check
	if (needsCheck(specimen.status)) {
		redirect(303, resolve('/(app)/sampel/[patient]/[category]/kelayakan', params));
	}
	return { specimen: { ...specimen } };
};

function advance(from: SpecimenStatus, to: SpecimenStatus): Actions[string] {
	return ({ cookies, params }) => {
		const specimen = requireSpecimen(cookies, params.patient, params.category);
		if (specimen.status !== from) {
			return fail(409, { message: 'Status sampel sudah berubah. Muat ulang halaman.' });
		}
		specimen.status = to;
	};
}

export const actions: Actions = {
	process: advance('layak', 'proses_uji'),
	finish: advance('proses_uji', 'diuji')
};