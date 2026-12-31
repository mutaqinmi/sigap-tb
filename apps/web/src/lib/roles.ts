// Matches the backend UserRole values that have a UI
export type Role = 'laboran' | 'pasien' | 'programer';

export const ROLE_LABELS: Record<Role, string> = {
	laboran: 'Laboran',
	pasien: 'Pasien',
	programer: 'Programer'
};

export type SessionUser = import('./api.ts').Schema['UserResponse'] & { role: Role };
