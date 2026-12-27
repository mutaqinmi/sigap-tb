import { z } from 'zod';
import { ANSWERS, PERIODS } from '#lib/sampleForm.ts';

const choice = (values: string[], message = 'Pilih salah satu.') =>
	z.string().refine((value) => values.includes(value), message);

const filled = (message: string) => z.string().trim().min(1, message);

// Checked even while other fields are still wrong, so all messages show at once
const always = () => true;

const patient = {
	nik: z
		.string()
		.trim()
		.min(1, 'NIK wajib diisi.')
		.regex(/^\d{16}$/, 'NIK harus 16 angka.'),
	phone: filled('Nomor HP wajib diisi.').regex(
		/^(\+62|0)8\d{7,11}$/,
		'Contoh nomor HP: 081234567890.'
	)
};

const screening = {
	diabetes: choice(ANSWERS),
	hiv: choice(ANSWERS),
	smoker: choice(ANSWERS),
	passive_smoker: choice(ANSWERS),
	tb_history: filled('Pilih salah satu.'),
	tb_last: z.string(),
	complaint: filled('Pilih salah satu.'),
	complaint_other: z.string().trim().max(200)
};

const lab = {
	period: choice(
		PERIODS.map((item) => item.value),
		'Periode pemeriksaan wajib dipilih.'
	),
	evaluation_month: z.string(),
	category: choice(['pagi', 'sewaktu'], 'Kategori sampel wajib dipilih.'),
	date: filled('Tanggal pengambilan wajib diisi.'),
	time: filled('Waktu pengambilan wajib diisi.'),
	storage: z.string().default('room'),
	facility: filled('Faskes pemeriksa wajib dipilih.'),
	notes: z.string().max(300, 'Catatan maksimal 300 huruf.')
};

type Screening = {
	tb_history: string;
	tb_last: string;
	complaint: string;
	complaint_other: string;
};

const lastDoseGiven = (data: Screening) =>
	!data.tb_history || data.tb_history === 'Belum pernah' || Boolean(data.tb_last);

const otherComplaintGiven = (data: Screening) =>
	data.complaint !== 'Lainnya' || Boolean(data.complaint_other?.trim());

const monthGiven = (data: { period: string; evaluation_month: string }) => {
	const month = Number(data.evaluation_month);
	return data.period !== 'tambahan' || (Number.isInteger(month) && month >= 6 && month <= 36);
};

const lastDose = { path: ['tb_last'], message: 'Pilih salah satu.', when: always };
const otherComplaint = { path: ['complaint_other'], message: 'Tulis keluhannya.', when: always };
const month = { path: ['evaluation_month'], message: 'Isi bulan ke 6 sampai 36.', when: always };

// One schema per step, then everything together for the server
export const STEP_SCHEMAS = [
	z.object(patient),
	z.object(screening).refine(lastDoseGiven, lastDose).refine(otherComplaintGiven, otherComplaint),
	z.object(lab).refine(monthGiven, month)
] as const;

export const sampleSchema = z
	.object({ ...patient, ...screening, ...lab })
	.refine(lastDoseGiven, lastDose)
	.refine(otherComplaintGiven, otherComplaint)
	.refine(monthGiven, month);
