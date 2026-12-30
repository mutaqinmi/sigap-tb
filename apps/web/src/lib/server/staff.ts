import { error } from '@sveltejs/kit';
import type { SessionUser } from '#lib/roles.ts';

// Form actions skip layout guards, so every load and action checks the role itself
export function requireStaff(user: SessionUser | undefined): SessionUser {
	if (user?.role !== 'programer') error(404, 'Halaman tidak ditemukan');
	return user;
}
