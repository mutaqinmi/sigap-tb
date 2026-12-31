import type { Role } from '#lib/roles.ts';
type DemoAccount = {
	username: string;
	password: string;
	role: Role;
	name?: string;
	email?: string;
};

export const DEMO_ACCOUNTS: DemoAccount[] = [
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
