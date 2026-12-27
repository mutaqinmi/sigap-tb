// Synthetic data only. Changes live in memory until the server restarts.
const DAY = 86_400_000;
const read = new Set<string>();

const items = [
	{
		id: 'obat-hari-ini',
		daysAgo: 0,
		time: '07:00',
		kind: 'obat',
		unread: true,
		title: 'Waktunya minum obat hari ini'
	},
	{
		id: 'periksa-bulan-2',
		daysAgo: 0,
		time: '09:45',
		kind: 'info',
		unread: false,
		title: 'Besok jadwal pemeriksaan bulan ke-2'
	},
	{
		id: 'keluhan',
		daysAgo: 1,
		time: '10:20',
		kind: 'info',
		unread: false,
		title: 'Keluhan Anda sudah ditindaklanjuti'
	},
	{
		id: 'ambil-obat',
		daysAgo: 14,
		time: '09:45',
		kind: 'obat',
		unread: false,
		title: '3 hari lagi jadwal ambil obat'
	}
] as const;

const longDate = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' });

const isUnread = (username: string, item: (typeof items)[number]) =>
	item.unread && !read.has(`${username}:${item.id}`);

export const hasUnread = (username: string) => items.some((item) => isUnread(username, item));

// Grouped by day, newest first
export function notificationGroups(username: string) {
	return [...new Set(items.map((item) => item.daysAgo))].map((daysAgo) => {
		const date = longDate.format(Date.now() - daysAgo * DAY);
		const label = daysAgo === 0 ? 'Hari Ini' : daysAgo === 1 ? 'Kemarin' : date;

		return {
			label,
			items: items
				.filter((item) => item.daysAgo === daysAgo)
				.map((item) => ({
					id: item.id,
					title: item.title,
					time: item.time,
					kind: item.kind,
					date: daysAgo > 1 ? date : `${daysAgo === 0 ? 'Hari ini' : 'Kemarin'}, ${date}`,
					unread: isUnread(username, item)
				}))
		};
	});
}

export function markRead(username: string, id: string): void {
	read.add(`${username}:${id}`);
}
