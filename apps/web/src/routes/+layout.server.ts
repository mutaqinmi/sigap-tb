import { browser } from '$app/env';
import type { LayoutServerLoad } from './$types';
import { QueryClient } from '@tanstack/svelte-query'

export const load: LayoutServerLoad = () => {
    const queryClient = new QueryClient({
        defaultOptions: { queries: { enabled: browser, staleTime: 60_000 } },
    })
    return { queryClient }
};