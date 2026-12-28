import { redirect } from '@sveltejs/kit';
import { superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { loginSchema } from '#lib/schemas/auth.ts';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { ROLE_LABELS } from '#lib/roles.ts';
import type { PageServerLoad } from './$types';
import { DEMO_ACCOUNTS } from '#lib/server/dummy/accounts.ts';

export const load: PageServerLoad = async ({ cookies, url }) => {
	if (getSessionUser(cookies)) redirect(303, '/beranda');

	return {
		form: await superValidate(zod4(loginSchema)),
		passwordChanged: url.searchParams.has('reset'),
		demos: DEMO_ACCOUNTS.map((account) => ({
			label: ROLE_LABELS[account.role],
			username: account.username,
			password: account.password
		}))
	};
};