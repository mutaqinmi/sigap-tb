import type { Cookies } from '@sveltejs/kit';
import { DEMO_ACCOUNTS } from '#lib/server/dummy/accounts.ts';
import type { SessionUser } from '#lib/roles.ts';

// DUMMY SESSION, NOT SECURE: the cookie only stores a demo username.
// Replace this module once the backend can log in and return the user's role.
const COOKIE = 'demo_session';

export function findAccount(username: string): SessionUser | undefined {
	return DEMO_ACCOUNTS.find((account) => account.username === username.trim().toLowerCase());
}

export function getSessionUser(cookies: Cookies): SessionUser | undefined {
	return findAccount(cookies.get(COOKIE) ?? '');
}

export function startSession(cookies: Cookies, user: SessionUser): void {
	cookies.set(COOKIE, user.username, { path: '/', maxAge: 60 * 60 });
}

export function endSession(cookies: Cookies): void {
	cookies.delete(COOKIE, { path: '/' });
}