import { error, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { fail, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { medicationSchema } from '#lib/schemas/medication.ts';
import { addMedication, patientDetail } from '#lib/server/dummy/patientRecords.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

// Only a confirmed patient is under treatment
function treated(code: string) {
	const patient = patientDetail(code);
	if (patient?.stage !== 'terindikasi') error(404, 'Pasien tidak ditemukan');
	return patient;
}

export const load: PageServerLoad = async ({ params, parent }) => {
	requireStaff((await parent()).user);
	const { code, name } = treated(params.code);

	return { patient: { code, name }, form: await superValidate(zod4(medicationSchema)) };
};

export const actions: Actions = {
	default: async ({ cookies, params, request }) => {
		requireStaff(getSessionUser(cookies));
		const { code } = treated(params.code);

		const form = await superValidate(request, zod4(medicationSchema));
		if (!form.valid) return fail(400, { form });
		if (!addMedication(code, form.data)) {
			return setError(form, 'name', 'Obat ini sudah ada di daftar.', { status: 409 });
		}

		redirect(303, `${resolve('/app/programer/pasien/[code]', { code })}?tab=obat`);
	}
};
