import { error } from '@sveltejs/kit';
import { findPatient } from '#lib/server/dummy/patients.ts';
import { DUMMY_SPECIMENS } from '#lib/server/dummy/specimens.ts';
import { groupByPatient } from '#lib/specimens.ts';
import type { PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ parent }) => {
	const { user } = await parent();
	if (user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	const groups = groupByPatient(DUMMY_SPECIMENS.map((item) => ({ ...item })));

	return { patients: groups.map((group) => ({ ...group, name: findPatient(group.nik)?.name })) };
};
