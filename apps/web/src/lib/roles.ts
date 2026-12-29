// Matches the backend UserRole values that have a UI
export type Role = 'laboran' | 'pasien' | 'programer_tb';

export const ROLE_LABELS: Record<Role, string> = {
	laboran: 'Laboran',
	pasien: 'Pasien',
	programer_tb: 'Programer'
};

export type SessionUser = {
	id: string;
    role: Role;
    username: string;
    email: string;
    full_name: string;
    last_login: Date;
};
