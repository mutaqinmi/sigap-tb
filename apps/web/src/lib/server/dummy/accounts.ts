import type { SessionUser } from '#lib/roles.ts';

// Synthetic demo accounts only. Never put real patient data here.
// Kept in memory: a changed password goes back to the default when the server restarts.
export type DemoAccount = SessionUser & { email: string; password: string };

const PASSWORD = 'demo1234';

export const DEMO_ACCOUNTS: DemoAccount[] = [
	{
		username: 'laboran',
		name: 'Demo Laboran',
		role: 'laboran',
		email: 'laboran@example.com',
		password: PASSWORD
	},
	{
		username: 'pasien',
		name: 'Demo Pasien',
		role: 'pasien',
		email: 'pasien@example.com',
		password: PASSWORD
	},
	{
		username: 'programertb',
		name: 'Demo Programer TB',
		role: 'programer_tb',
		email: 'programertb@example.com',
		password: PASSWORD
	},
	{
		username: 'pendamping',
		name: 'Demo Pendamping',
		role: 'pendamping',
		email: 'pendamping@example.com',
		password: PASSWORD
	}
];
