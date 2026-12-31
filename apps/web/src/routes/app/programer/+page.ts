import { browser } from '$app/env';
import { staffHome } from '#lib/queries/staffHome.ts';
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	const { queryClient, user } = await parent();
	// Start the same query on navigation or link preload. The page observes its result and errors.
	if (browser) void queryClient.query(staffHome(user)).catch(() => undefined);
};
