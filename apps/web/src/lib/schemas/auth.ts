import { z } from 'zod';

export const loginSchema = z.object({
	username: z.string().trim().min(1, 'ID atau username wajib diisi.'),
	password: z.string().min(1, 'Kata sandi wajib diisi.')
});

export const forgotSchema = z.object({
	method: z.enum(['email', 'programer']).default('email'),
	username: z.string().trim().min(1, 'Username wajib diisi.')
});

export const resetSchema = z
	.object({
		password: z.string().min(8, 'Kata sandi minimal 8 karakter.'),
		confirm: z.string().min(1, 'Ulangi kata sandi baru.')
	})
	.refine((data) => data.password === data.confirm, {
		message: 'Kata sandi tidak sama.',
		path: ['confirm']
	});

export type ForgotMessage = { method: 'email' | 'programer'; token: string };
