import { error } from '@sveltejs/kit';
import { DUMMY_SPECIMENS } from '#lib/server/dummy/specimens.ts';
import { groupByPatient } from '#lib/specimens.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	return { patients: groupByPatient(DUMMY_SPECIMENS) };
};