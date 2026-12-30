import { superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { loginSchema } from '#lib/schemas/auth.ts';
import { ROLE_LABELS, type Role } from '#lib/roles.ts';
import type { PageServerLoad } from './$types';

type DemoAccount = {
	readonly username: string
	readonly password: string
	readonly role: Role
};

const DEMO_ACCOUNTS: DemoAccount[] = [
	{
		username: 'programer',
		password: 'programer#123',
		role: 'programer'
	},
	{
		username: 'laboran',
		password: 'laboran#123',
		role: 'laboran'
	},
	{
		username: 'pasien',
		password: 'pasien#123',
		role: 'pasien'
	}
];

export const load: PageServerLoad = async ({ url }) => {
	return {
		form: await superValidate(zod4(loginSchema)),
		passwordChanged: url.searchParams.has('reset'),
		demos: DEMO_ACCOUNTS.map((account: DemoAccount) => ({
			label: ROLE_LABELS[account.role],
			username: account.username,
			password: account.password
		}))
	};
};
