import type { SessionUser } from '#lib/roles.ts';

// Synthetic demo accounts only. Never put real patient data here.
export const DEMO_PASSWORD = 'demo1234';

export const DEMO_ACCOUNTS: SessionUser[] = [
	{ username: 'laboran01', name: 'Demo Laboran', role: 'laboran' },
	{ username: 'dokter12', name: 'Demo Dokter', role: 'dokter' },
	{ username: 'pasien011', name: 'Demo Pasien', role: 'pasien' }
];