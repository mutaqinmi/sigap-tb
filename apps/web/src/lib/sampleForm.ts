// Choices of the new sample form, shared by the page and its schema
export const ANSWERS = ['Ya', 'Tidak', 'Tidak Diketahui'];

export const SCREENING_QUESTIONS = [
	['diabetes', 'Riwayat diabetes melitus'],
	['hiv', 'Status HIV'],
	['smoker', 'Merokok'],
	['passive_smoker', 'Perokok pasif']
] as const;

export const PERIODS = [
	{ value: 'awal', label: 'Pemeriksaan awal' },
	{ value: 'bulan_2', label: 'Evaluasi bulan ke-2' },
	{ value: 'bulan_5', label: 'Evaluasi bulan ke-5' },
	{ value: 'tambahan', label: 'Evaluasi tambahan' }
];

// Only the first examination uses TCM, the follow-ups use a microscope
export const methodOf = (period: string) =>
	!period ? '' : period === 'awal' ? 'TCM' : 'Mikroskopis';
