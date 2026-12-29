import { z } from 'zod';

export const SEXES = ['Laki-laki', 'Perempuan'] as const;

// Every field is text so an untouched input is simply empty
export const patientSchema = z
	.object({
		nik: z
			.string()
			.trim()
			.regex(/^\d{16}$/, 'NIK harus 16 angka.')
			.default(''),
		name: z
			.string()
			.trim()
			.min(1, 'Nama wajib diisi.')
			.max(100, 'Maksimal 100 karakter.')
			.default(''),
		sex: z.string().default(''),
		birthDate: z.string().default(''),
		phone: z
			.string()
			.trim()
			.regex(/^((\+62|0)\d{8,13})?$/, 'Nomor HP tidak valid.')
			.default(''),
		email: z.union([z.literal(''), z.email('Format email tidak valid.')]).default('')
	})
	.superRefine((data, context) => {
		const require = (valid: boolean, path: string, message: string) => {
			if (!valid) context.addIssue({ code: 'custom', path: [path], message });
		};

		require((SEXES as readonly string[]).includes(data.sex), 'sex', 'Pilih jenis kelamin.');
		require(data.birthDate !== '', 'birthDate', 'Tanggal lahir wajib diisi.');
	});

export type PatientForm = z.infer<typeof patientSchema>;
