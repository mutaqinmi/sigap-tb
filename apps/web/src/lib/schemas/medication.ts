import { z } from 'zod';

export const MEDICINES = [
	'OAT KDT Fase Intensif (4KDT)',
	'OAT KDT Fase Lanjutan (2KDT)',
	'Vitamin B6 (Piridoksin) 10 mg'
] as const;
export const TABLETS = ['1', '2', '3', '4', '5'] as const;

// The amount is chosen by the officer; the app never suggests a dose
export const medicationSchema = z.object({
	name: z.string().default('').refine(oneOf(MEDICINES), 'Pilih nama obat.'),
	tablets: z.string().default('').refine(oneOf(TABLETS), 'Pilih jumlah tablet.'),
	time: z
		.string()
		.default('')
		.refine((value) => /^([01]\d|2[0-3]):[0-5]\d$/.test(value), 'Jam minum wajib diisi.')
});

export type MedicationForm = z.infer<typeof medicationSchema>;

function oneOf(values: readonly string[]) {
	return (value: string) => values.includes(value);
}
