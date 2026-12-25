import { fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { deadlineOf, ELIGIBILITY_CHECKS, needsCheck } from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies, params }) => {
	const specimen = requireSpecimen(cookies, params.patient, params.category);
	if (!needsCheck(specimen.status)) {
		redirect(303, resolve('/(app)/sampel/[patient]/[category]', params));
	}
	return { specimen: { ...specimen } };
};

const changed = 'Status sampel sudah berubah. Muat ulang halaman.';

export const actions: Actions = {
	accept: async ({ cookies, params, request }) => {
		const specimen = requireSpecimen(cookies, params.patient, params.category);
		if (!needsCheck(specimen.status)) return fail(409, { message: changed });

		const checked = (await request.formData()).getAll('check');
		if (!ELIGIBILITY_CHECKS.every((item) => checked.includes(item))) {
			return fail(400, { message: 'Centang semua poin, atau pilih Tidak Layak.' });
		}
		if (deadlineOf(specimen) <= Date.now()) {
			return fail(400, { message: 'Batas simpan sudah lewat. Pilih Tidak Layak.' });
		}

		specimen.status = 'layak';
		specimen.receivedAt ??= Date.now();
		redirect(303, resolve('/(app)/sampel/[patient]/[category]', params));
	},

	reject: async ({ cookies, params, request }) => {
		const specimen = requireSpecimen(cookies, params.patient, params.category);
		if (!needsCheck(specimen.status)) return fail(409, { message: changed });

		const value = (await request.formData()).get('reason');
		const reason = typeof value === 'string' ? value.trim() : '';
		if (!reason) return fail(400, { reasonMessage: 'Alasan wajib diisi.' });

		specimen.status = 'tidak_layak';
		specimen.receivedAt ??= Date.now();
		specimen.rejectionReason = reason;
		redirect(303, resolve('/(app)/sampel'));
	}
};
