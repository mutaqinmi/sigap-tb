import { error } from '@sveltejs/kit';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { openSpecimen } from '#lib/server/openSpecimen.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
};

const text = (value: FormDataEntryValue | null) => (typeof value === 'string' ? value : '');

export const actions: Actions = {
	// Redirects are relative to the page that posts, so the camera has its own action
	default: async ({ cookies, request }) => {
		const form = await request.formData();
		openSpecimen(requireSpecimen(cookies, text(form.get('patient')), text(form.get('category'))));
	}
};
