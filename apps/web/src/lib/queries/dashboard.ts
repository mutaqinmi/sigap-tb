import type { Schema } from '#lib/api.ts';
import { readApi } from './read.ts';

export async function hasUnread(signal: AbortSignal) {
	return (await readApi(signal, '/api/v1/notifications', '?limit=1')).unread_count > 0;
}

export function visitView(visit: Schema['Visit']) {
	const start = new Date(visit.starts_at);
	return {
		id: visit.id,
		title: visit.kind === 'pickup' ? 'Ambil obat' : 'Kontrol',
		date:
			start.toLocaleString('id-ID', {
				dateStyle: 'long',
				timeStyle: 'short',
				timeZone: 'Asia/Jakarta'
			}) + ' WIB',
		time: start.toLocaleTimeString('id-ID', { timeStyle: 'short', timeZone: 'Asia/Jakarta' }),
		done: visit.status === 'completed'
	};
}
