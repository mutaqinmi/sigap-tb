// Notifications of the Programer TB. Synthetic only; read state lives in memory.
const DAY = 86_400_000;
const read = new Set<string>();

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

const isUnread = (username: string, item: (typeof items)[number]) =>
	item.unread && !read.has(`${username}:${item.id}`);

export const hasUnread = (username: string) => items.some((item) => isUnread(username, item));

// Same shape as the patient notifications, so both share one screen
export function notificationGroups(username: string) {
	return [...new Set(items.map((item) => item.daysAgo))].map((daysAgo) => {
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
					unread: isUnread(username, item)
				}))
		};
	});
}

export function markRead(username: string, id: string): void {
	read.add(`${username}:${id}`);
}
