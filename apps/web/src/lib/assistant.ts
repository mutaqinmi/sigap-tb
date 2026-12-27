// Canned replies for the demo, not an AI model. Keyword matching cannot understand
// every sentence, so the screen also tells the patient where to go in an emergency.
export type Reply = {
	kind: 'crisis' | 'urgent' | 'medicine' | 'schedule' | 'note';
	text: string;
};

// Checked from the top: the most dangerous match wins
const RULES: (Reply & { pattern: RegExp })[] = [
	{
		kind: 'crisis',
		pattern:
			/bunuh diri|(ingin|mau|pengen) mati|akhiri hidup|mengakhiri hidup|(sakiti|menyakiti) diri/i,
		text: 'Saya ikut prihatin Anda merasa seberat ini. Tolong hubungi 119 atau datang ke IGD terdekat sekarang, dan minta orang terdekat menemani Anda.'
	},
	{
		kind: 'urgent',
		pattern:
			/darah|sesak|sulit (ber)?napas|susah (ber)?napas|nyeri dada|pingsan|kejang|kuning|kabur|penglihatan/i,
		text: 'Keluhan ini perlu segera diperiksa. Hubungi puskesmas sekarang atau datang ke IGD terdekat. Jangan menunggu jadwal berikutnya.'
	},
	{
		kind: 'medicine',
		pattern: /obat|dosis|tablet|mual|muntah|gatal|pusing/i,
		text: 'Saya tidak bisa memberi saran soal obat atau dosis. Jangan mengubah atau menghentikan obat tanpa arahan dokter. Sampaikan keluhan ini ke petugas puskesmas.'
	},
	{
		kind: 'schedule',
		pattern: /jadwal|kontrol|periksa/i,
		text: 'Ini jadwal pemeriksaan Anda berikutnya. Perubahan jadwal hanya bisa dilakukan oleh petugas.'
	}
];

export function replyTo(message: string): Reply {
	const rule = RULES.find((item) => item.pattern.test(message));
	if (rule) return { kind: rule.kind, text: rule.text };

	return {
		kind: 'note',
		text: 'Terima kasih sudah bercerita. Bila keluhan memburuk, segera hubungi puskesmas.'
	};
}
