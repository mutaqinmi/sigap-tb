import { redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { fail, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { patientSchema } from '#lib/schemas/patient.ts';
import { registerPatient } from '#lib/server/dummy/patientRecords.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

// Today in the facility's time zone, as date inputs expect it
const today = () =>
	new Intl.DateTimeFormat('sv-SE', { dateStyle: 'short', timeZone: 'Asia/Jakarta' }).format(
		Date.now()
	);

export const load: PageServerLoad = async ({ parent }) => {
	requireStaff((await parent()).user);
	return { form: await superValidate(zod4(patientSchema), { errors: false }), today: today() };
};

export const actions: Actions = {
	default: async ({ cookies, request }) => {
		requireStaff(getSessionUser(cookies));

		const form = await superValidate(request, zod4(patientSchema));
		if (!form.valid) return fail(400, { form });
		if (form.data.birthDate > today()) {
			return setError(form, 'birthDate', 'Tanggal lahir tidak boleh di masa depan.');
		}

		const patient = registerPatient(form.data);
		if (!patient) return setError(form, 'nik', 'NIK sudah terdaftar.', { status: 409 });

		redirect(303, `${resolve('/app/programer/pasien/[code]', { code: patient.code })}?baru=1`);
	}
};
