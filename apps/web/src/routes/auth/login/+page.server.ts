import { DEMO_ACCOUNTS } from '#lib/server/dummy/accounts.ts';
import { superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { loginSchema } from '#lib/schemas/auth.ts';
import { ROLE_LABELS } from '#lib/roles.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ url }) => {
	return {
		form: await superValidate(zod4(loginSchema)),
		passwordChanged: url.searchParams.has('reset'),
		demos: import.meta.env.DEV
			? DEMO_ACCOUNTS.slice(0, 3).map((account) => ({
					label: ROLE_LABELS[account.role],
					username: account.username,
					password: account.password
				}))
			: []
	};
};
