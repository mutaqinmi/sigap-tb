// Data the Programer TB keeps about each registered patient. Synthetic only; everything lives
// in memory until the server restarts. The list of patients itself stays in patients.ts, so a
// patient registered here can also be picked by the laboran.
import type { MedicationForm } from '#lib/schemas/medication.ts';
import type { PatientForm } from '#lib/schemas/patient.ts';
import type { SpecimenDetail, SpecimenPeriod } from '#lib/specimens.ts';
import { PATIENTS, type Patient } from './patients.ts';
import { DUMMY_SPECIMENS } from './specimens.ts';

// Suspected until the Programer TB confirms the patient by hand
export type PatientStage = 'terduga' | 'terindikasi';

type PatientRecord = { stage: PatientStage; email?: string };

const records = new Map<string, PatientRecord>([
	['P-0711A', { stage: 'terindikasi', email: 'pasien.dua@example.com' }],
	['P-0707E', { stage: 'terindikasi', email: 'pasien.enam@example.com' }],
	['P-0712A', { stage: 'terduga', email: 'fajar@example.com' }]
]);

const recordOf = (code: string): PatientRecord => records.get(code) ?? { stage: 'terduga' };

export const listPatients = () =>
	PATIENTS.map(({ code, nik, name, sex }) => ({
		code,
		nik,
		name,
		sex,
		stage: recordOf(code).stage,
		hasResult: releasedResults(code).length > 0
	}));

export function patientDetail(code: string) {
	const patient = PATIENTS.find((item) => item.code === code);
	return patient && { ...patient, ...recordOf(code) };
}

function newCode() {
	const taken = new Set(PATIENTS.map((item) => item.code));
	const highest = Math.max(...PATIENTS.map((item) => Number(item.code.slice(2, 6))));
	let code = '';
	for (let number = highest + 1; !code || taken.has(code); number++) {
		code = `P-${String(number).padStart(4, '0')}A`;
	}
	return code;
}

// Returns nothing when the NIK is already registered
export function registerPatient(data: PatientForm) {
	if (PATIENTS.some((item) => item.nik === data.nik)) return;

	const patient: Patient = {
		code: newCode(),
		nik: data.nik,
		name: data.name,
		sex: data.sex as Patient['sex'],
		birthDate: data.birthDate,
		phone: data.phone || undefined
	};
	PATIENTS.unshift(patient);
	records.set(patient.code, { stage: 'terduga', email: data.email || undefined });
	return patient;
}

export function markIndicated(code: string) {
	records.set(code, { ...recordOf(code), stage: 'terindikasi' });
}

// Only results the laboran has signed and sent reach the Programer TB
export const releasedResults = (code: string) =>
	DUMMY_SPECIMENS.filter(
		(item): item is SpecimenDetail & { result: NonNullable<SpecimenDetail['result']> } =>
			item.patientCode === code && Boolean(item.result?.approvedAt)
	).toSorted((a, b) => b.result.examinedAt - a.result.examinedAt);

// URL form of a period: "awal", "bulan_2", "bulan_5" or "tambahan-7"
export const periodKey = (period: SpecimenPeriod, month?: number) =>
	period === 'tambahan' ? `tambahan-${month}` : period;

const PERIOD_TITLES: Record<string, string> = {
	awal: 'Awal',
	bulan_2: 'Bulan ke-2',
	bulan_5: 'Bulan ke-5'
};

export const periodTitle = (key: string) =>
	PERIOD_TITLES[key] ?? `Tambahan Bulan ke-${key.split('-')[1]}`;

// The three scheduled examinations always show, extra ones only once they exist
export function examinationsOf(code: string) {
	const released = new Set(
		releasedResults(code).map((item) => periodKey(item.period, item.evaluationMonth))
	);
	const extra = DUMMY_SPECIMENS.filter(
		(item) => item.patientCode === code && item.period === 'tambahan'
	).map((item) => periodKey(item.period, item.evaluationMonth));

	return [...new Set(['awal', 'bulan_2', 'bulan_5', ...extra])].map((key) => ({
		key,
		title: `Hasil Pemeriksaan ${periodTitle(key)}`,
		available: released.has(key)
	}));
}

const MEDICATIONS = [
	{
		name: 'OAT KDT Fase Intensif (4KDT)',
		time: 'Pagi sebelum makan (07:00)',
		dose: '1 x 3 tablet'
	},
	{ name: 'Vitamin B6 (Piridoksin) 10 mg', time: 'Malam hari (20:00)', dose: '1 x 1 tablet' }
];

const VISITS = [
	{ title: 'Ambil obat TBC', date: '5 Januari 2027', done: true },
	{ title: 'Evaluasi Pengobatan TB', date: '5 Februari 2027', done: false }
];

// New patients have no treatment yet
const TREATED = new Set(['P-0711A', 'P-0707E']);

const prescribed = new Map<string, typeof MEDICATIONS>();

export const medicationsOf = (code: string) => [
	...(TREATED.has(code) ? MEDICATIONS : []),
	...(prescribed.get(code) ?? [])
];

// Returns false when the patient already has this medicine
export function addMedication(code: string, data: MedicationForm): boolean {
	if (medicationsOf(code).some((item) => item.name === data.name)) return false;

	const item = { name: data.name, time: `Pukul ${data.time}`, dose: `1 x ${data.tablets} tablet` };
	prescribed.set(code, [...(prescribed.get(code) ?? []), item]);
	return true;
}
export const visitsOf = (code: string) => (TREATED.has(code) ? VISITS : []);

// Stands in for the summary the agent would draft for the Programer TB to review
export type Insight = {
	// Strength of each factor, 0 to 100
	factors: { label: string; value: number }[];
	history: { points: number[]; caption: string };
	// One row per symptom, one level (0 none to 3 severe) per check
	symptoms: { label: string; levels: number[] }[];
};

const INSIGHTS: Record<string, Insight> = {
	'P-0711A': {
		factors: [
			{ label: 'MTB terdeteksi', value: 100 },
			{ label: 'Kuantitas Sedang', value: 69 },
			{ label: 'Batuk > 2 minggu', value: 55 },
			{ label: 'Penurunan Berat Badan', value: 40 },
			{ label: 'Resistensi Rifampisin', value: 0 }
		],
		history: { points: [18, 26, 34, 44, 60, 76], caption: 'Skor 76 · MTB terdeteksi' },
		symptoms: [
			{ label: 'Batuk > 2 minggu', levels: [1, 2, 2, 3, 3, 3, 3] },
			{ label: 'Demam', levels: [0, 0, 1, 1, 2, 2, 2] },
			{ label: 'BB turun', levels: [0, 0, 0, 1, 1, 2, 2] },
			{ label: 'Keringat dingin di malam hari', levels: [0, 0, 0, 0, 0, 1, 1] },
			{ label: 'Sesak', levels: [0, 0, 0, 0, 0, 0, 0] }
		]
	}
};

export const insightOf = (code: string) => INSIGHTS[code] ?? null;
