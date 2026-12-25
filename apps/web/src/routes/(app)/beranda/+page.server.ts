import { error, fail } from '@sveltejs/kit';
import { scannedToday, specimensOf } from '#lib/server/dummy/scans.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { openSpecimen } from '#lib/server/openSpecimen.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	// Only the laboran home is designed, other roles keep the placeholder
	return { scans: user.role === 'laboran' ? scannedToday() : null };
};

const text = (value: FormDataEntryValue | null) => (typeof value === 'string' ? value.trim() : '');

export const actions: Actions = {
	// Manual patient ID, used when the QR cannot be read
	check: async ({ cookies, request }) => {
		if (getSessionUser(cookies)?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

		const patientCode = text((await request.formData()).get('patient')).toUpperCase();
		if (!patientCode) return fail(400, { message: 'Isi ID pasien dulu.' });

		const matches = specimensOf(patientCode);
		if (matches.length === 0) return fail(404, { message: 'ID pasien tidak ditemukan.' });
		if (matches.length === 1) openSpecimen(matches[0]);

		return { choices: matches.map((item) => ({ ...item })) };
	},

	// One known sample: a scanned QR or a choice between morning and spot sample
	open: async ({ cookies, request }) => {
		const form = await request.formData();
		openSpecimen(requireSpecimen(cookies, text(form.get('patient')), text(form.get('category'))));
	}
};
