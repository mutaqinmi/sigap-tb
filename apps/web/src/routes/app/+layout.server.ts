import { error } from '@sveltejs/kit';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = ({ locals }) => {
    if (!locals.user) error(404, 'Halaman tidak ditemukan');

    return { user: locals.user };
};
