import { error, redirect } from '@sveltejs/kit';
import * as lab from '#lib/server/dummy/labNotifications.ts';
import * as patient from '#lib/server/dummy/patientNotifications.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import * as staff from '#lib/server/dummy/staffNotifications.ts';
import type { SessionUser } from '#lib/roles.ts';
import type { Actions, PageServerLoad } from './$types';

// Each role reads its own notifications, the screen is the same
function storeFor(user: SessionUser | undefined) {
	if (user?.role === 'pasien') return { user, ...patient };
	if (user?.role === 'laboran') return { user, ...lab };
	if (user?.role === 'programer_tb') return { user, ...staff };
	error(404, 'Halaman tidak ditemukan');
}

export const load: PageServerLoad = async ({ parent }) => {
	const store = storeFor((await parent()).user);
	return { groups: store.notificationGroups(store.user.username) };
};

export const actions: Actions = {
	read: async ({ cookies, request }) => {
		const store = storeFor(getSessionUser(cookies));

		const id = (await request.formData()).get('id');
		if (typeof id !== 'string') return;

		store.markRead(store.user.username, id);
		// A laboran notification also opens the list it talks about
		const href = store.user.role === 'laboran' ? lab.notificationHref(id) : undefined;
		if (href) redirect(303, href);
	}
};
