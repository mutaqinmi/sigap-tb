import { redirect } from '@sveltejs/kit';
import { message, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { loginSchema } from '#lib/schemas/auth.ts';
import { DEMO_ACCOUNTS } from '#lib/server/dummy/accounts.ts';
import { findAccount, getSessionUser, startSession } from '#lib/server/dummy/session.ts';
import { ROLE_LABELS } from '#lib/roles.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ cookies, url }) => {
	if (getSessionUser(cookies)) redirect(303, '/beranda');

	return {
		form: await superValidate(zod4(loginSchema)),
		passwordChanged: url.searchParams.has('reset'),
		// Demo credentials are public on purpose, they only fill in the form
		demos: DEMO_ACCOUNTS.map((account) => ({
			label: ROLE_LABELS[account.role],
			username: account.username,
			password: account.password
		}))
	};
};

export const actions: Actions = {
	default: async ({ request, cookies }) => {
		const form = await superValidate(request, zod4(loginSchema));
		const { username, password } = form.data;
		// Never send the password back to the browser
		form.data.password = '';

		if (!form.valid) return message(form, '', { status: 400 });

		const account = findAccount(username);
		if (!account || account.password !== password) {
			return message(form, 'Username atau kata sandi salah.', { status: 401 });
		}

		startSession(cookies, account);
		redirect(303, '/beranda');
	}
};
