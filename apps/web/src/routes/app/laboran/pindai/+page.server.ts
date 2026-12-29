import { error } from '@sveltejs/kit';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { findByCode } from '#lib/server/dummy/specimens.ts';
import { openSpecimen } from '#lib/server/openSpecimen.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
};

export const actions: Actions = {
	// Redirects are relative to the page that posts, so the camera has its own action
	default: async ({ cookies, request }) => {
		const code = (await request.formData()).get('code');
		const specimen = typeof code === 'string' ? findByCode(code) : undefined;
		// Actions skip the load guard, so the role is checked here as well
		if (getSessionUser(cookies)?.role !== 'laboran' || !specimen) {
			error(404, 'Halaman tidak ditemukan');
		}
		openSpecimen(specimen);
	}
};
