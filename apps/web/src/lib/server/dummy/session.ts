import type { Cookies } from '@sveltejs/kit';
import type { Role, SessionUser } from '#lib/roles.ts';

type DemoAccount = {
	readonly username: string
	readonly password: string
	readonly role: Role
};

const DEMO_ACCOUNTS: DemoAccount[] = [
	{
		username: 'programer',
		password: 'programer#123',
		role: 'programer'
	},
	{
		username: 'laboran',
		password: 'laboran#123',
		role: 'laboran'
	},
	{
		username: 'pasien',
		password: 'pasien#123',
		role: 'pasien'
	}
];

// DUMMY SESSION, NOT SECURE: the cookie only stores a demo username.
// Replace this module once the backend can log in and return the user's role.
const COOKIE = 'demo_session';
// Who is using the patient account. A label for the records, not an access right.
const COMPANION = 'demo_companion';

export function findAccount(username: string) {
	return DEMO_ACCOUNTS.find((account) => account.username === username.trim().toLowerCase());
}

export function getSessionUser(cookies: Cookies): DemoAccount | undefined {
	const account = findAccount(cookies.get(COOKIE) ?? '');
	// The user object reaches the browser, so the password must stay out of it
	return account && { username: account.username, role: account.role, password: account.password };
}

// undefined until the choice screen is answered
export function getCompanion(cookies: Cookies): boolean | undefined {
	const value = cookies.get(COMPANION);
	return value === undefined ? undefined : value === '1';
}

export function setCompanion(cookies: Cookies, companion: boolean): void {
	cookies.set(COMPANION, companion ? '1' : '0', { path: '/', maxAge: 60 * 60 });
}

export function startSession(cookies: Cookies, user: SessionUser): void {
	// Every login asks again
	cookies.delete(COMPANION, { path: '/' });
	cookies.set(COOKIE, user.username, { path: '/', maxAge: 60 * 60 });
}

export function endSession(cookies: Cookies): void {
	cookies.delete(COOKIE, { path: '/' });
	cookies.delete(COMPANION, { path: '/' });
}
