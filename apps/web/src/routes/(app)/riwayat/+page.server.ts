import { error } from '@sveltejs/kit';
import { DUMMY_SPECIMENS } from '#lib/server/dummy/specimens.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	return { specimens: DUMMY_SPECIMENS.toSorted((a, b) => b.collectedAt - a.collectedAt) };
};