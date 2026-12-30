import { error, redirect } from '@sveltejs/kit';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = ({ locals }) => {
	if (!locals.user) redirect(303, '/auth/login');
	if (locals.user.role !== 'pasien') error(404, 'Halaman tidak ditemukan');

	//! Hardcoded, should be fetched from the database.
	return { companion: false };
};
