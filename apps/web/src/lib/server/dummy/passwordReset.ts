import { findAccount } from './session.ts';

// DEMO ONLY: no email is sent and everything is lost when the server restarts
const LIFETIME = 15 * 60 * 1000;
const tokens = new Map<string, { username: string; expiresAt: number }>();

// Requests waiting for the Programer TB screen, which does not exist yet
export const RESET_REQUESTS = new Set<string>();

export function createResetToken(username: string): string {
	const token = crypto.randomUUID();
	tokens.set(token, { username, expiresAt: Date.now() + LIFETIME });
	return token;
}

export function accountForToken(token: string) {
	const entry = tokens.get(token);
	if (!entry || entry.expiresAt <= Date.now()) return undefined;
	return findAccount(entry.username);
}

// Returns false when the link is unknown, expired, or already used
export function resetPassword(token: string, password: string): boolean {
	const account = accountForToken(token);
	if (!account) return false;
	account.password = password;
	tokens.delete(token);
	return true;
}
