// Extra profile data of the demo accounts, keyed by username. Synthetic only.
export const PROFILES: Record<
	string,
	{ id: string; fullName: string; facility?: string; accompanies?: string }
> = {
	laboran: { id: 'LAB-001', fullName: 'Nadia Contoh', facility: 'Puskesmas Mangkubumi' },
	pasien: { id: 'PSN-001', fullName: 'Fajar Ramadhan' },
	programertb: { id: 'PTB-001', fullName: 'Dimas Contoh', facility: 'Puskesmas Mangkubumi' },
	pendamping: { id: 'PDM-001', fullName: 'Sari Contoh', accompanies: 'Fajar Ramadhan' }
};
