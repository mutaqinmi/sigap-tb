import type { Schema } from '#lib/api.ts';
import { readApi } from './read.ts';

const titles: Record<string, string> = {
	complaint_follow_up_requested: 'Permintaan tindak lanjut keluhan',
	complaint_emergency_reported: 'Laporan darurat perlu ditinjau',
	complaint_emergency_marked: 'Programer menandai keluhan gawat darurat',
	complaint_pending: 'Keluhan baru menunggu tinjauan',
	visit_booked: 'Jadwal kunjungan baru',
	visit_rescheduled: 'Jadwal kunjungan berubah',
	report_final: 'Hasil pemeriksaan tersedia'
};
function view(item: Schema['Notice']) {
	const created = new Date(item.created_at);
	return {
		id: item.id,
		kind: item.event.startsWith('complaint_') ? 'keluhan' : item.event,
		title: titles[item.event] ?? 'Pemberitahuan baru',
		unread: !item.read_at,
		date: created.toLocaleDateString('id-ID', { dateStyle: 'long', timeZone: 'Asia/Jakarta' }),
		time: created.toLocaleTimeString('id-ID', { timeStyle: 'short', timeZone: 'Asia/Jakarta' })
	};
}
export async function inbox(signal: AbortSignal) {
	const groups = new Map<string, ReturnType<typeof view>[]>();
	for (let offset = 0; ; offset += 100) {
		const { items } = await readApi(signal, '/api/v1/notifications', '?limit=100&offset=' + offset);
		for (const notice of items) {
			const item = view(notice);
			if (!groups.has(item.date)) groups.set(item.date, []);
			groups.get(item.date)?.push(item);
		}
		if (items.length < 100) break;
	}
	return { groups: Array.from(groups, ([label, items]) => ({ label, items })) };
}
