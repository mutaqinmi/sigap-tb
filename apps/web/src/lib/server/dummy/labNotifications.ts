// Notifications of the laboran. Synthetic only; read state lives in memory.
const DAY = 86_400_000;
const read = new Set<string>();

const waiting = { kind: 'obat', href: '/sampel', title: '4 sampel menunggu pemeriksaan' } as const;
const sent = { kind: 'info', href: '/sampel' } as const;

const items = [
	{ ...waiting, id: 'menunggu', daysAgo: 0, time: '09:45', unread: true },
	{
		...sent,
		id: 'kiriman',
		daysAgo: 0,
		time: '08:30',
		unread: false,
		title: '5 sampel dikirim dari faskes lain'
	},
	{
		...sent,
		id: 'kiriman-kemarin',
		daysAgo: 1,
		time: '10:20',
		unread: false,
		title: '3 sampel dikirim dari faskes lain'
	},
	{ ...waiting, id: 'menunggu-lama', daysAgo: 13, time: '09:45', unread: false }
];

const longDate = new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' });

const isUnread = (username: string, item: (typeof items)[number]) =>
	item.unread && !read.has(`${username}:${item.id}`);

export const hasUnread = (username: string) => items.some((item) => isUnread(username, item));

// Same shape as the patient notifications, so every role shares one screen
export function notificationGroups(username: string) {
	return [...new Set(items.map((item) => item.daysAgo))].map((daysAgo) => {
		const date = longDate.format(Date.now() - daysAgo * DAY);
		const day = daysAgo === 0 ? 'Hari ini' : daysAgo === 1 ? 'Kemarin' : null;

		return {
			label: daysAgo === 0 ? 'Hari Ini' : (day ?? date),
			items: items
				.filter((item) => item.daysAgo === daysAgo)
				.map((item) => ({
					id: item.id,
					title: item.title,
					time: item.time,
					kind: item.kind,
					href: item.href,
					date: day ? `${day}, ${date}` : date,
					unread: isUnread(username, item)
				}))
		};
	});
}

export const notificationHref = (id: string) => items.find((item) => item.id === id)?.href;

export function markRead(username: string, id: string): void {
	read.add(`${username}:${id}`);
}
