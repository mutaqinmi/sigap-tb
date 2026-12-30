import { error, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { fail, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { methodOf } from '#lib/sampleForm.ts';
import { sampleSchema } from '#lib/schemas/sample.ts';
import { DESTINATION_FACILITIES, ORIGIN_FACILITY } from '#lib/server/dummy/facilities.ts';
import { findPatient } from '#lib/server/dummy/patients.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { addSpecimen } from '#lib/server/dummy/specimens.ts';
import type { SpecimenCategory, SpecimenPeriod } from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
	// Date and time in the facility's local time, as the form inputs expect them
	const [today, now] = new Intl.DateTimeFormat('sv-SE', {
		dateStyle: 'short',
		timeStyle: 'short',
		timeZone: 'Asia/Jakarta'
	})
		.format(Date.now())
		.split(' ');

	return {
		form: await superValidate({ date: today, time: now }, zod4(sampleSchema), { errors: false }),
		originFacility: ORIGIN_FACILITY,
		facilities: DESTINATION_FACILITIES,
		today
	};
};

export const actions: Actions = {
	// Screening answers are not stored: they include health data the dummy store does not need
	register: async ({ cookies, request }) => {
		if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

		const form = await superValidate(request, zod4(sampleSchema));
		if (!form.valid) return fail(400, { form });
		const data = form.data;

		// The patient data always comes from the registration, never from the browser
		const patient = findPatient(data.nik);
		if (!patient) return setError(form, 'nik', 'NIK belum terdaftar di Programer TB.');

		if (![ORIGIN_FACILITY, ...DESTINATION_FACILITIES].includes(data.facility)) {
			return setError(form, 'facility', 'Pilih faskes dari daftar.');
		}

		const collectedAt = Date.parse(`${data.date}T${data.time}:00+07:00`);
		if (!(collectedAt <= Date.now())) {
			return setError(form, 'time', 'Waktu pengambilan tidak boleh di masa depan.');
		}

		const category = data.category as SpecimenCategory;
		const specimen = addSpecimen({
			patientCode: patient.code,
			nik: patient.nik,
			category,
			testMethod: methodOf(data.period) === 'TCM' ? 'TCM' : 'Mikroskopis',
			period: data.period as SpecimenPeriod,
			evaluationMonth: data.period === 'tambahan' ? Number(data.evaluation_month) : undefined,
			collectedAt,
			storage: data.storage === 'fridge' ? 'refrigerator' : 'suhu_ruangan',
			originFacility: ORIGIN_FACILITY,
			examiningFacility: data.facility,
			notes: data.notes.trim() || undefined
		});
		if (!specimen) {
			return setError(
				form,
				'category',
				'Sampel kategori ini pada periode tersebut sudah terdaftar.',
				{
					status: 409
				}
			);
		}

		redirect(303, resolve('/app/laboran/sampel/[code]/qr', { code: specimen.code }));
	}
};
