import { error } from '@sveltejs/kit';
import { NAVIGATION } from '#lib/navigation.ts';
import type { PageServerLoad } from './$types';

// Patient screens opened from the home screen instead of the menu
// const PATIENT_PAGES: Record<string, string> = {
// 	asisten: 'Asisten Keluhan',
// 	'data-kesehatan': 'Data Kesehatan Awal',
// 	notifikasi: 'Notifikasi'
// };

// Placeholder pages. A real route folder with the same name takes priority over this one.
export const load: PageServerLoad = async ({ params, parent }) => {
	const { user } = await parent();
	const item = NAVIGATION[user.role].find((entry) => entry.slug === params.section);

	// const extra =
	// 	user.role === 'pasien'
	// 		? PATIENT_PAGES[params.section]
	// 		: user.role === 'programer' && params.section === 'kelola-akses'
	// 			? 'Kelola Akun Akses'
	// 			: undefined;
	const title = item?.label;

	if (!title) error(404, 'Halaman tidak ditemukan');

	return { title };
};
