import type { Cookies } from '@sveltejs/kit';
import { DEMO_ACCOUNTS } from './accounts.ts';
import type { SessionUser } from '#lib/roles.ts';

// DUMMY SESSION, NOT SECURE: the cookie only stores a demo username.
// Replace this module once the backend can log in and return the user's role.
const COOKIE = 'demo_session';

export function findAccount(username: string) {
	return DEMO_ACCOUNTS.find((account) => account.username === username.trim().toLowerCase());
}

export function getSessionUser(cookies: Cookies): SessionUser | undefined {
	const account = findAccount(cookies.get(COOKIE) ?? '');
	// The user object reaches the browser, so the password must stay out of it
	return account && { username: account.username, name: account.name, role: account.role };
}

export function startSession(cookies: Cookies, user: SessionUser): void {
	cookies.set(COOKIE, user.username, { path: '/', maxAge: 60 * 60 });
}

export function endSession(cookies: Cookies): void {
	cookies.delete(COOKIE, { path: '/' });
}
