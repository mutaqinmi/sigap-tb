import { error, fail, redirect } from '@sveltejs/kit';
import { setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { specimenCodeSchema } from '#lib/schemas/specimen.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { findByCode } from '#lib/server/dummy/specimens.ts';
import { openSpecimen } from '#lib/server/openSpecimen.ts';
import type { Specimen } from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');
	if (locals.user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	return {
		//! Hardcoded, should be fetched from the database.
		scans: [
			{
				id: '1',
				code: 'SW-7K3Q9D',
				period: 'awal',
				patientCode: 'P-0712A',
				nik: '9901011503940001',
				category: 'sewaktu',
				status: 'dikumpulkan'
			},
			{
				id: '2',
				code: 'PG-4M8T2X',
				period: 'bulan_2',
				patientCode: 'P-0711A',
				nik: '9901012208810002',
				category: 'pagi',
				status: 'proses_uji'
			},
			{
				id: '3',
				code: 'SW-9RHF6C',
				period: 'bulan_2',
				patientCode: 'P-0711A',
				nik: '9901012208810002',
				category: 'sewaktu',
				status: 'selesai'
			}
		] satisfies Specimen[],
		lab: {
			name: locals.user.full_name,
			//! Hardcoded, should be fetched from the database.
			facility: 'Puskesmas Mangkubumi'
		},
		//! Hardcoded, should be fetched from the database.
		labUnread: true,
		codeForm: await superValidate(zod4(specimenCodeSchema))
	};
};

export const actions: Actions = {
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
