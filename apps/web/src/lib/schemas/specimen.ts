import { z } from 'zod';
import { SPECIMEN_CODE } from '#lib/specimenCode.ts';

export const specimenCodeSchema = z.object({
	code: z
		.string()
		.trim()
		.toUpperCase()
		.min(1, 'ID QR spesimen wajib diisi.')
		.regex(SPECIMEN_CODE, 'Format ID: PG-XXXXXX atau SW-XXXXXX.')
});
