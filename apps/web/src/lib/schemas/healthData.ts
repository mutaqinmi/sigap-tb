import { z } from 'zod';

export const HISTORY = [
	'Belum pernah',
	'Pernah, sampai selesai',
	'Pernah, berhenti di tengah',
	'Sedang minum'
] as const;

export const LAST_TAKEN = [
	'Kurang dari 5 tahun lalu',
	'5 tahun atau lebih',
	'Tidak ingat'
] as const;

export const COMPLAINTS = [
	'Tidak ada',
	'Batuk 2 minggu atau lebih',
	'Batuk darah',
	'Demam',
	'Keringat dingin di malam hari',
	'Berat badan turun',
	'Sesak napas',
	'Lainnya'
] as const;

// Every field is text so an untouched radio group is simply empty
export const healthDataSchema = z
	.object({
		history: z.string().default(''),
		lastTaken: z.string().default(''),
		complaint: z.string().default(''),
		other: z.string().trim().max(200, 'Maksimal 200 karakter.').default('')
	})
	.superRefine((data, context) => {
		const require = (valid: boolean, path: string, message: string) => {
			if (!valid) context.addIssue({ code: 'custom', path: [path], message });
		};

		require((HISTORY as readonly string[]).includes(data.history), 'history', 'Pilih salah satu.');
		require(data.history === 'Belum pernah' ||
			(LAST_TAKEN as readonly string[]).includes(data.lastTaken), 'lastTaken', 'Pilih salah satu.');
		require((COMPLAINTS as readonly string[]).includes(
			data.complaint
		), 'complaint', 'Pilih salah satu.');
		require(data.complaint !== 'Lainnya' || data.other !== '', 'other', 'Isi keluhan Anda.');
	});

export type HealthData = z.infer<typeof healthDataSchema>;

// Drops answers to hidden questions, so they neither get stored nor count as a change
export const cleanHealthData = (data: HealthData): HealthData => ({
	history: data.history,
	lastTaken: data.history === 'Belum pernah' ? '' : data.lastTaken,
	complaint: data.complaint,
	other: data.complaint === 'Lainnya' ? data.other.trim() : ''
});
