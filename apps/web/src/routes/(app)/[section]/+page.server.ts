import { error } from '@sveltejs/kit';
import { NAVIGATION } from '#lib/navigation.ts';
import type { PageServerLoad } from './$types';

// Placeholder pages. A real route folder with the same name takes priority over this one.
export const load: PageServerLoad = async ({ params, parent }) => {
	const { user } = await parent();
	const item = NAVIGATION[user.role].find((entry) => entry.slug === params.section);

	if (!item) error(404, 'Halaman tidak ditemukan');

	return { title: item.label };
};