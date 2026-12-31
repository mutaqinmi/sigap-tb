import { createMutation, useQueryClient, type QueryClient } from '@tanstack/svelte-query';
import { api, type Schema } from '#lib/api.ts';
import { resolve } from '$app/paths';

export function useLogout() {
	const client = useQueryClient();
	return createMutation(() => ({
		mutationFn: async () => {
			await api.post('/auth/logout', {});
		},
		onSuccess: () => {
			sessionChanged(client);
			window.location.replace(resolve('/auth/login'));
		}
	}));
}

export function usePasswordChange() {
	const client = useQueryClient();
	return createMutation(() => ({
		mutationFn: async (body: Schema['PasswordChange']) => {
			await api.patch('/auth/password', body);
		},
		onSuccess: () => {
			sessionChanged(client);
			window.location.replace(resolve('/auth/login') + '?reset=1');
		}
	}));
}

// Broadcast only an invalidation signal. Each tab rechecks its own HttpOnly session.
let channel: BroadcastChannel | undefined;
export function observeSession(client: QueryClient) {
	const reset = () => {
		client.clear();
		window.location.reload();
	};
	const restored = (event: PageTransitionEvent) => {
		if (event.persisted) reset();
	};
	window.addEventListener('pageshow', restored);
	if (typeof BroadcastChannel !== 'undefined') {
		channel = new BroadcastChannel('sigap-session');
		channel.onmessage = reset;
	}
	return () => {
		window.removeEventListener('pageshow', restored);
		channel?.close();
		channel = undefined;
	};
}
export function sessionChanged(client: QueryClient) {
	client.clear();
	channel?.postMessage('changed');
}
