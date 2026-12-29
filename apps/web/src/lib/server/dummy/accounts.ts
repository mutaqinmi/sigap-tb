import type { SessionUser } from '#lib/roles.ts';

export type DemoAccount = SessionUser & { email: string; password: string };

export const DEMO_ACCOUNTS: DemoAccount[] = [
	{
		username: 'laboran',
		name: 'Demo Laboran',
		role: 'laboran',
		email: 'laboran@example.com',
		password: "laboran#123"
	},
	{
		username: 'pasien',
		name: 'Demo Pasien',
		role: 'pasien',
		email: 'pasien@example.com',
		password: "pasien#123"
	},
	{
		username: 'programer',
		name: 'Demo Programer',
		role: 'programer_tb',
		email: 'programer@example.com',
		password: "programer#123"
	}
];
