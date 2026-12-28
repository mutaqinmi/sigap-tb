// Matches the backend UserRole values that have a UI
export type Role = 'laboran' | 'pasien' | 'programer_tb';

export const ROLE_LABELS: Record<Role, string> = {
	laboran: 'Laboran',
	pasien: 'Pasien',
	programer_tb: 'Programer TB'
};

export type SessionUser = {
	username: string;
	name: string;
	role: Role;
};
