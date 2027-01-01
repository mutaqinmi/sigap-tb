import { z } from 'zod';
import { RESULT_FILE } from '#lib/specimens.ts';

const filled = (message: string) => z.string().min(1, message);

export const resultSchema = z.object({
	date: filled('Tanggal pemeriksaan wajib diisi.'),
	time: filled('Waktu pemeriksaan wajib diisi.'),
	outcome: z.enum(['positif', 'negatif', 'invalid', 'error', 'no_result'], {
		error: 'Pilih hasil pemeriksaan.'
	}),
	// Only filled when the bacteria is detected
	quantity: z.enum(['', 'trace', 'sangat_rendah', 'rendah', 'sedang', 'tinggi']),
	rifampicin: z.enum(['', 'terdeteksi', 'tidak terdeteksi', 'indeterminate']),
	file: z
		.instanceof(File)
		.refine((file) => RESULT_FILE.types.includes(file.type), 'File harus PDF.')
		.refine(
			(file) => file.size <= RESULT_FILE.maxMb * 1024 * 1024,
			`Ukuran file maksimal ${RESULT_FILE.maxMb} MB.`
		)
		.optional(),
	notes: z.string().max(300, 'Catatan maksimal 300 huruf.')
});

// Keep technical failures distinct while recording a retryable invalid attempt.
export function assayFields(
	{
		outcome,
		quantity: amount,
		rifampicin: resistance
	}: Pick<z.infer<typeof resultSchema>, 'outcome' | 'quantity' | 'rifampicin'>,
	tcm: boolean
) {
	const detected = outcome === 'positif';
	const technical = outcome === 'positif' || outcome === 'negatif' ? 'valid' : outcome;
	const resultStatus =
		technical !== 'valid'
			? 'invalid'
			: !detected
				? 'negatif'
				: tcm && resistance === 'terdeteksi'
					? 'rif_resisten'
					: tcm && amount === 'trace'
						? 'trace'
						: 'positif';

	return {
		technical_outcome: technical,
		result: resultStatus,
		mycobacterium_tuberculosis_indication:
			technical !== 'valid' ? 'tidak valid' : detected ? 'terdeteksi' : 'tidak terdeteksi',
		quantity: detected && tcm && amount ? amount : null,
		rifampicin_resistance: detected && tcm && resistance ? resistance : null
	} as const;
}
