import { redirect } from '@sveltejs/kit';
import { getSessionUser, setCompanion } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies }) => {
	const user = getSessionUser(cookies);
	if (!user) redirect(303, '/login');
	// Only the patient account is shared with a companion
	if (user.role !== 'pasien') redirect(303, '/beranda');
};

export const actions: Actions = {
	default: async ({ cookies, request }) => {
		if (getSessionUser(cookies)?.role !== 'pasien') redirect(303, '/login');

		const choice = (await request.formData()).get('user');
		setCompanion(cookies, choice === 'pendamping');
		redirect(303, '/beranda');
	}
};
