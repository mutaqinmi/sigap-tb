import { redirect } from '@sveltejs/kit';
import { profileView } from '#lib/server/dummy/profileView.ts';
import { endSession, getCompanion, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies }) => {
	const profile = profileView(
		getSessionUser(cookies)?.username ?? '',
		getCompanion(cookies) === true
	);
	if (!profile) redirect(303, '/login');

	return { profile };
};

export const actions: Actions = {
	logout: ({ cookies }) => {
		endSession(cookies);
		redirect(303, '/login');
	}
};
