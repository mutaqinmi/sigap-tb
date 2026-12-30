import { error } from '@sveltejs/kit';
import { getSessionUser } from '#lib/server/dummy/session.ts';
import { requireStaff } from '#lib/server/staff.ts';
import type { Actions, PageServerLoad } from './$types';

const DAY = 86_400_000;
const read = new Set<string>();

//! Hardcoded, should be fetched from the database.
const items = [
	{
		id: 'keluhan-baru',
		daysAgo: 0,
		time: '07:00',
		kind: 'keluhan',
		unread: true,
		title: 'Keluhan baru dari pasien'
	},
	{
		id: 'hasil-masuk',
		daysAgo: 0,
		time: '09:45',
		kind: 'info',
		unread: false,
		title: 'Hasil pemeriksaan P-0711A sudah masuk'
	},
	{
		id: 'belum-konfirmasi',
		daysAgo: 1,
		time: '10:20',
		kind: 'info',
		unread: false,
		title: 'Pasien belum konfirmasi minum obat 2 hari'
	}
] as const;

const longDate = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' });
const notificationIds = new Set<string>(items.map((item) => item.id));

function isUnread(username: string, item: (typeof items)[number]) {
	return item.unread && !read.has(`${username}:${item.id}`);
}

export const load: PageServerLoad = async ({ parent }) => {
	const user = requireStaff((await parent()).user);

	return {
		groups: [...new Set(items.map((item) => item.daysAgo))].map((daysAgo) => {
			const date = longDate.format(Date.now() - daysAgo * DAY);
			const day = daysAgo === 0 ? 'Hari ini' : 'Kemarin';

			return {
				label: daysAgo === 0 ? 'Hari Ini' : 'Kemarin',
				items: items
					.filter((item) => item.daysAgo === daysAgo)
					.map((item) => ({
						id: item.id,
						title: item.title,
						time: item.time,
						kind: item.kind,
						date: `${day}, ${date}`,
						unread: isUnread(user.username, item)
					}))
			};
		})
	};
};

export const actions: Actions = {
	read: async ({ cookies, request }) => {
		const user = requireStaff(getSessionUser(cookies));
		const id = (await request.formData()).get('id');
		if (typeof id !== 'string' || !notificationIds.has(id)) {
			error(400, 'Notifikasi tidak valid.');
		}

		read.add(`${user.username}:${id}`);
	}
};
