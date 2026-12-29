import { error, fail } from '@sveltejs/kit';
import { setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { specimenCodeSchema } from '#lib/schemas/specimen.ts';
import { markTaken, patientHome } from '#lib/server/dummy/patientHome.ts';
import { PROFILES } from '#lib/server/dummy/profiles.ts';
import { scannedToday } from '#lib/server/dummy/scans.ts';
import { getCompanion, getSessionUser } from '#lib/server/dummy/session.ts';
import { findByCode } from '#lib/server/dummy/specimens.ts';
import { staffHome } from '#lib/server/staffHome.ts';
import { openSpecimen } from '#lib/server/openSpecimen.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role === 'pasien') {
		return { scans: null, codeForm: null, patient: patientHome(user.username) };
	}
	if (user.role === 'programer_tb') {
		return { scans: null, codeForm: null, patient: null, staff: staffHome(user.username) };
	}
	// The other roles without a design keep the placeholder
	if (user.role !== 'laboran') return { scans: null, codeForm: null, patient: null };

	return {
		scans: scannedToday(),
		lab: {
			name: PROFILES[user.username].fullName ?? user.name,
			facility: PROFILES[user.username].facility ?? ''
		},
		codeForm: await superValidate(zod4(specimenCodeSchema)),
		patient: null
	};
};

export const actions: Actions = {
	taken: ({ cookies }) => {
		const user = getSessionUser(cookies);
		if (user?.role !== 'pasien') error(404, 'Halaman tidak ditemukan');
		markTaken(user.username, getCompanion(cookies) === true);
	},

	// Manual sample code, used when the QR cannot be read
	check: async ({ cookies, request }) => {
		if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

		const form = await superValidate(request, zod4(specimenCodeSchema));
		if (!form.valid) return fail(400, { form });

		const specimen = findByCode(form.data.code);
		if (!specimen) {
			return setError(form, 'code', 'ID QR spesimen tidak ditemukan.', { status: 404 });
		}

		openSpecimen(specimen);
	}
};
