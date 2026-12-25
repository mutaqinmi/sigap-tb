import { redirect } from '@sveltejs/kit';
import { endSession } from '#lib/server/dummy/session.ts';
import type { Actions } from './$types';

export const actions: Actions = {
	logout: ({ cookies }) => {
		endSession(cookies);
		redirect(303, '/login');
	}
};