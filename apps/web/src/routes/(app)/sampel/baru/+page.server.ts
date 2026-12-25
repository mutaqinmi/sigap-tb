import { error, fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { ORIGIN_FACILITY } from '#lib/server/dummy/facilities.ts';
import { PATIENTS } from '#lib/server/dummy/patients.ts';
import { PATIENT_SCREENING } from '#lib/server/dummy/screening.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { addSpecimen } from '#lib/server/dummy/specimens.ts';
import { CATEGORIES } from '#lib/specimens.ts';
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

	return { originFacility: ORIGIN_FACILITY, screening: PATIENT_SCREENING, today, now };
};

export const actions: Actions = {
	// Screening answers are not stored: they include health data the dummy store does not need
	register: async ({ cookies, request }) => {
		if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

		const form = await request.formData();
		const text = (name: string) => {
			const value = form.get(name);
			return typeof value === 'string' ? value.trim() : '';
		};

		const patientCode = text('patient_code').toUpperCase();
		const name = text('name');
		const category = CATEGORIES.find((item) => item.value === text('category'))?.value;
		const collectedAt = Date.parse(`${text('date')}T${text('time')}:00+07:00`);
		const birth = Date.parse(text('birth_date'));
		const examiningFacility = text('facility');

		if (!/^[A-Z0-9-]{1,20}$/.test(patientCode)) {
			return fail(400, { message: 'ID pasien hanya boleh berisi huruf, angka, dan tanda hubung.' });
		}
		if (!name || !category || !examiningFacility || Number.isNaN(birth)) {
			return fail(400, { message: 'Lengkapi semua isian sampel.' });
		}
		if (!(collectedAt <= Date.now())) {
			return fail(400, { message: 'Waktu pengambilan sampel tidak boleh di masa depan.' });
		}

		const added = addSpecimen({
			patientCode,
			category,
			testMethod: text('method') === 'Mikroskopis' ? 'Mikroskopis' : 'TCM',
			collectedAt,
			storage: text('storage') === 'fridge' ? 'refrigerator' : 'suhu_ruangan',
			originFacility: ORIGIN_FACILITY,
			examiningFacility,
			notes: text('notes').slice(0, 300) || undefined
		});
		if (!added) return fail(409, { message: 'Sampel pasien untuk kategori ini sudah terdaftar.' });

		PATIENTS[patientCode] ??= {
			name,
			age: Math.floor((Date.now() - birth) / (365.25 * 24 * 60 * 60 * 1000))
		};
		redirect(
			303,
			resolve('/(app)/sampel/[patient]/[category]/qr', { patient: patientCode, category })
		);
	}
};
