import { hasUnread } from '#lib/server/dummy/labNotifications.ts';
import { redirect } from '@sveltejs/kit';
import { getCompanion, getSessionUser } from '#lib/server/dummy/session.ts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = ({ cookies, url }) => {
	// Reading the pathname makes this guard run again on every client-side navigation
	void url.pathname;

	const user = getSessionUser(cookies);
	if (!user) redirect(303, '/login');

	const companion = getCompanion(cookies);
	if (user.role === 'pasien' && companion === undefined) redirect(303, '/pengguna');

	const labUnread = user.role === 'laboran' && hasUnread(user.username);
	return { user, companion: companion === true, labUnread };
};
