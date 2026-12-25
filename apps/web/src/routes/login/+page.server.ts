import { fail, redirect } from '@sveltejs/kit';
import { DEMO_ACCOUNTS, DEMO_PASSWORD } from '#lib/server/dummy/accounts.ts';
import { findAccount, getSessionUser, startSession } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies }) => {
	if (getSessionUser(cookies)) redirect(303, '/beranda');
	return { demoUsernames: DEMO_ACCOUNTS.map((account) => account.username) };
};

const text = (value: FormDataEntryValue | null) => (typeof value === 'string' ? value : '');

export const actions: Actions = {
	login: async ({ request, cookies }) => {
		const form = await request.formData();
		const username = text(form.get('username'));
		const user = findAccount(username);

		if (!user || text(form.get('password')) !== DEMO_PASSWORD) {
			return fail(401, { username, message: 'Username atau kata sandi salah.' });
		}

		startSession(cookies, user);
		redirect(303, '/beranda');
	},

	// One-tap sign in for judges and testing
	demo: async ({ request, cookies }) => {
		const form = await request.formData();
		const user = findAccount(text(form.get('demo')));

		if (!user) return fail(400, { username: '', message: 'Akun demo tidak ditemukan.' });

		startSession(cookies, user);
		redirect(303, '/beranda');
	}
};