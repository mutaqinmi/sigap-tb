import { error } from '@sveltejs/kit';
import { patientHome } from '#lib/server/dummy/patientHome.ts';
import { staffSchedule } from '#lib/server/staffSchedule.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent, url }) => {
	const { user } = await parent();
	if (user.role === 'pasien') return { visits: patientHome(user.username).visits, staff: null };
	if (user.role !== 'programer_tb') error(404, 'Halaman tidak ditemukan');

	return { visits: null, staff: staffSchedule(user.username, url.searchParams.get('tanggal')) };
};
