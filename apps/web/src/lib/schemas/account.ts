import { z } from 'zod';

export const laboranSchema = z.object({
	name: z.string().trim().min(3, 'Nama lengkap minimal 3 huruf.').max(100).default(''),
	username: z
		.string()
		.trim()
		.toLowerCase()
		.regex(/^[a-z0-9._]{4,20}$/, '4–20 karakter: huruf, angka, titik, atau garis bawah.')
		.default(''),
	email: z
		.string()
		.trim()
		.max(100)
		.refine((value) => z.email().safeParse(value).success, 'Isi email yang benar.')
		.default('')
});

export type LaboranForm = z.infer<typeof laboranSchema>;
