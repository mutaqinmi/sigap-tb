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
		username: 'programertb',
		name: 'Demo Programer TB',
		role: 'programer_tb',
		email: 'programertb@example.com',
		password: "programertb#123"
	},
	{
		username: 'pendamping',
		name: 'Demo Pendamping',
		role: 'pendamping',
		email: 'pendamping@example.com',
		password: "pendamping#123"
	}
];