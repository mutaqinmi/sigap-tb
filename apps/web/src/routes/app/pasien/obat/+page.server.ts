import { error } from '@sveltejs/kit';
import { markTaken, patientHome } from '#lib/server/dummy/patientHome.ts';
import { getCompanion, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return { medication: patientHome(user.username).medication };
};

export const actions: Actions = {
	taken: ({ cookies }) => {
		const user = getSessionUser(cookies);
		if (user?.role !== 'pasien') error(404, 'Halaman tidak ditemukan');
		markTaken(user.username, getCompanion(cookies) === true);
	}
};
