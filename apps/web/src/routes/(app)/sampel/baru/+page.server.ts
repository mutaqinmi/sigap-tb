import { error } from '@sveltejs/kit';
import { ORIGIN_FACILITY } from '#lib/server/dummy/facilities.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');
	return { originFacility: ORIGIN_FACILITY };
};