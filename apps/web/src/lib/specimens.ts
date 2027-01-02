export type SpecimenCategory = 'pagi' | 'sewaktu';

export type SpecimenStatus =
	| 'dikumpulkan'
	| 'dalam_perjalanan'
	| 'diterima'
	| 'layak'
	| 'tidak_layak'
	| 'proses_uji' // UI only for now, the backend has no matching status
	| 'diuji'
	| 'selesai';

// Every examination period takes its own samples, each with its own QR code
export type SpecimenPeriod = 'awal' | 'bulan_2' | 'bulan_5' | 'tambahan';

export type Specimen = {
	id: string;
	// Printed on the pot and stored in its QR, unique for every sample
	code: string;
	period: SpecimenPeriod | 'unknown';
	// Only for the extra evaluation
	evaluationMonth?: number;
	patientCode: string;
	category: SpecimenCategory | 'unknown';
	status: SpecimenStatus;
	published?: boolean;
	outgoing?: boolean;
	sender?: string;
	receiver?: string;
};

// Same values as the backend storage_method
export type StorageMethod = 'suhu_ruangan' | 'refrigerator';

// Keep the original labels with the API values.
const options = (...labels: string[]) =>
	labels.map((label) => ({ value: label.toLowerCase().replace(' ', '_'), label }));

export const QUANTITY_OPTIONS = options('Trace', 'Sangat Rendah', 'Rendah', 'Sedang', 'Tinggi');

export const RIFAMPICIN_OPTIONS = [
	{ value: 'tidak terdeteksi', label: 'Sensitif' },
	{ value: 'terdeteksi', label: 'Resisten' },
	{ value: 'indeterminate', label: 'Indeterminate' }
];

export const RESULT_FILE = { types: ['application/pdf'], maxMb: 10 };

export type LabResult = {
	examinedAt: number;
	supervisor: string;
	quantity?: string;
	rifampicin?: string;
	fileName?: string;
	notes?: string;
	// Set when the laboran signs the draft and sends it to the reviewer
	approvedAt?: number;
};

export type SpecimenDetail = Specimen & {
	nik: string;
	period: SpecimenPeriod;
	category: SpecimenCategory;
	testMethod: 'TCM' | 'Mikroskopis';
	collectedAt: number;
	storage: StorageMethod;
	originFacility: string;
	examiningFacility: string;
	notes?: string;
	rejectionReason?: string;
	result?: LabResult;
	// Moments shown on the status timeline
	receivedAt?: number;
	startedAt?: number;
};

export const STORAGE: Record<StorageMethod, { label: string; hours: number }> = {
	suhu_ruangan: { label: 'Disimpan di suhu ruang', hours: 24 },
	refrigerator: { label: 'Disimpan di refrigerator', hours: 7 * 24 }
};

export const deadlineOf = (specimen: SpecimenDetail) =>
	specimen.collectedAt + STORAGE[specimen.storage].hours * 60 * 60 * 1000;

export const ELIGIBILITY_CHECKS = [
	'Wadah utuh',
	'Label cocok',
	'Volume cukup',
	'Sisa waktu dan suhu sesuai SOP'
];

// Statuses that still have to pass the eligibility check
export const needsCheck = (status: SpecimenStatus) =>
	status === 'dikumpulkan' || status === 'dalam_perjalanan' || status === 'diterima';

export const CATEGORIES: { value: SpecimenCategory; label: string }[] = [
	{ value: 'pagi', label: 'Sampel Pagi' },
	{ value: 'sewaktu', label: 'Sampel Sewaktu' }
];

const waiting = { label: 'Menunggu Pemeriksaan', color: 'text-amber-700' };

const STATUS: Record<SpecimenStatus, { label: string; color: string }> = {
	dikumpulkan: { label: 'Dikumpulkan', color: 'text-amber-700' },
	dalam_perjalanan: { label: 'Dalam perjalanan', color: 'text-primary' },
	diterima: waiting,
	layak: waiting,
	tidak_layak: { label: 'Tidak Layak', color: 'text-red-700' },
	proses_uji: { label: 'Proses Uji', color: 'text-indigo-600' },
	diuji: { label: 'Proses Uji', color: 'text-primary' },
	selesai: { label: 'Pemeriksaan Selesai', color: 'text-primary' }
};

export const statusOf = (specimen: Specimen) =>
	specimen.published ? { label: 'Hasil Keluar', color: 'text-primary' } : STATUS[specimen.status];

export function periodLabel({
	period,
	evaluationMonth
}: Pick<Specimen, 'period' | 'evaluationMonth'>) {
	if (period === 'unknown') return 'Periode belum dicatat';
	if (period === 'tambahan' && !evaluationMonth) return 'Evaluasi tambahan';
	if (period === 'awal') return 'Pemeriksaan awal';
	if (period === 'tambahan') return `Evaluasi tambahan bulan ke-${evaluationMonth}`;
	return `Evaluasi bulan ke-${period === 'bulan_2' ? 2 : 5}`;
}

// Treatment order, extra evaluations follow their month
const periodOrder = ({ period, evaluationMonth = 0 }: Specimen) =>
	({ unknown: -1, awal: 0, bulan_2: 2, bulan_5: 5, tambahan: evaluationMonth })[period];

// Patients keep the order of the list. Inside a patient the latest period comes first.
export function groupByPatient<T extends Specimen>(specimens: T[]) {
	const patients = Map.groupBy(specimens, (item) => item.patientCode);

	return [...patients].map(([patientCode, items]) => {
		const sorted = items.toSorted((a, b) => periodOrder(b) - periodOrder(a));
		const periods = Map.groupBy(sorted, periodLabel);
		return {
			patientCode,
			total: items.length,
			periods: [...periods].map(([label, samples]) => ({ label, samples }))
		};
	});
}
