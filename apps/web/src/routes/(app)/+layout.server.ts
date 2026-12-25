import { redirect } from '@sveltejs/kit';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = ({ cookies, url }) => {
	// Reading the pathname makes this guard run again on every client-side navigation
	void url.pathname;

	const user = getSessionUser(cookies);
	if (!user) redirect(303, '/login');

	return { user };
};