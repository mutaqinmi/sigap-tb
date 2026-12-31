import { QueryClient } from '@tanstack/svelte-query';
import type { LayoutLoad } from './$types';
import { browser } from '$app/env';
import { isAxiosError } from 'axios';

export const load: LayoutLoad = () => {
	const queryClient = new QueryClient({
		defaultOptions: {
			queries: {
				enabled: browser,
				staleTime: 15_000,
				retry: (attempt, e) =>
					attempt < 1 && isAxiosError(e) && (!e.response || e.response.status >= 500)
			},
			mutations: { retry: false, gcTime: 0 }
		}
	});
	return { queryClient };
};
