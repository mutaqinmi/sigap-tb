// Matches the backend UserRole enum (without 'admin', which has no UI yet)
export type Role = 'laboran' | 'dokter' | 'pasien';

export type SessionUser = {
	username: string;
	name: string;
	role: Role;
};