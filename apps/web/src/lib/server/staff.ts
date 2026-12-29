import { error } from '@sveltejs/kit';
import type { SessionUser } from '#lib/roles.ts';
import { hasUnread } from './dummy/staffNotifications.ts';
import { PROFILES } from './dummy/profiles.ts';

// Form actions skip layout guards, so every load and action checks the role itself
export function requireStaff(user: SessionUser | undefined): SessionUser {
	if (user?.role !== 'programer_tb') error(404, 'Halaman tidak ditemukan');
	return user;
}

// Shown on top of every main menu screen of the Programer TB
export function staffHeader(username: string) {
	const profile = PROFILES[username];
	return {
		name: profile.fullName,
		facility: profile.facility ?? '',
		hasUnread: hasUnread(username)
	};
}
