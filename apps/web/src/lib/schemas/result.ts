import { z } from 'zod';
import { RESULT_FILE } from '#lib/specimens.ts';

const filled = (message: string) => z.string().min(1, message);

export const resultSchema = z.object({
	date: filled('Tanggal pemeriksaan wajib diisi.'),
	time: filled('Waktu pemeriksaan wajib diisi.'),
	supervisor: filled('Penanggungjawab lab wajib dipilih.'),
	// Only filled when the bacteria is detected
	quantity: z.string(),
	rifampicin: z.string(),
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
