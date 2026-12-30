import { error, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import type { Actions, PageServerLoad } from './$types';

const sampleNotificationIds = new Set(['menunggu', 'kiriman', 'kiriman-kemarin', 'menunggu-lama']);

export const load: PageServerLoad = ({ locals }) => {
	if (!locals.user) redirect(302, '/auth/login');
	if (locals.user.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

	//! Hardcoded, should be fetched from the database.
	return {
		groups: [
			{
				label: 'Hari Ini',
				items: [
					{
						id: 'menunggu',
						title: '4 sampel menunggu pemeriksaan',
						time: '09:45',
						kind: 'obat',
						href: '/app/laboran/sampel',
						date: 'Hari ini, 30 Desember 2026',
						unread: true
					},
					{
						id: 'kiriman',
						title: '5 sampel dikirim dari faskes lain',
						time: '08:30',
						kind: 'info',
						href: '/app/laboran/sampel',
						date: 'Hari ini, 30 Desember 2026',
						unread: false
					}
				]
			},
			{
				label: 'Kemarin',
				items: [
					{
						id: 'kiriman-kemarin',
						title: '3 sampel dikirim dari faskes lain',
						time: '10:20',
						kind: 'info',
						href: '/app/laboran/sampel',
						date: 'Kemarin, 29 Desember 2026',
						unread: false
					}
				]
			},
			{
				label: '17 Desember 2026',
				items: [
					{
						id: 'menunggu-lama',
						title: '4 sampel menunggu pemeriksaan',
						time: '09:45',
						kind: 'obat',
						href: '/app/laboran/sampel',
						date: '17 Desember 2026',
						unread: false
					}
				]
			}
		]
	};
};

export const actions: Actions = {
	read: async ({ cookies, request }) => {
		const user = getSessionUser(cookies);
		if (user?.role !== 'laboran') error(404, 'Halaman tidak ditemukan');

		const id = (await request.formData()).get('id');
		if (typeof id !== 'string') return;

		if (sampleNotificationIds.has(id)) redirect(303, resolve('/app/laboran/sampel'));
	}
};
