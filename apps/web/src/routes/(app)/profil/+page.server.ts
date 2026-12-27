import { redirect } from '@sveltejs/kit';
import { endSession, findAccount, getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';
import { PROFILES } from '#lib/server/dummy/profiles.ts';

export const load: PageServerLoad = ({ cookies }) => {
	const account = findAccount(getSessionUser(cookies)?.username ?? '');
	if (!account) redirect(303, '/login');

	// Only these fields go to the browser, never the password
	return { profile: { ...PROFILES[account.username], email: account.email } };
};

export const actions: Actions = {
	logout: ({ cookies }) => {
		endSession(cookies);
		redirect(303, '/login');
	}
};