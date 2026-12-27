import { error } from '@sveltejs/kit';
import { markRead, notificationGroups } from '#lib/server/dummy/patientNotifications.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	return { groups: notificationGroups(user.username) };
};

export const actions: Actions = {
	read: async ({ cookies, request }) => {
		const user = getSessionUser(cookies);
		if (user?.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

		const id = (await request.formData()).get('id');
		if (typeof id === 'string') markRead(user.username, id);
	}
};
