import { z } from 'zod';

export const QUOTAS = ['4', '6', '8', '10', '12'] as const;

// Date and time in the facility's time zone, in the format date and time inputs use
const jakarta = (options: Intl.DateTimeFormatOptions) =>
	new Intl.DateTimeFormat('sv-SE', { ...options, timeZone: 'Asia/Jakarta' }).format(Date.now());

export const todayJakarta = () => jakarta({ dateStyle: 'short' });
export const nowJakarta = () => jakarta({ timeStyle: 'short' });

// Every field is text so an untouched input is simply empty
export const scheduleSchema = z
	.object({
		date: z.string().default(''),
		start: z.string().default(''),
		end: z.string().default(''),
		quota: z.string().default('6')
	})
	.superRefine((data, context) => {
		const require = (valid: boolean, path: string, message: string) => {
			if (!valid) context.addIssue({ code: 'custom', path: [path], message });
		};
		const time = /^([01]\d|2[0-3]):[0-5]\d$/;
		const today = todayJakarta();

		require(/^\d{4}-\d{2}-\d{2}$/.test(data.date), 'date', 'Tanggal praktik wajib diisi.');
		if (data.date) require(data.date >= today, 'date', 'Tanggal sudah lewat.');
		require(time.test(data.start), 'start', 'Jam mulai wajib diisi.');
		require(time.test(data.end), 'end', 'Jam selesai wajib diisi.');
		if (time.test(data.start) && time.test(data.end)) {
			require(data.end > data.start, 'end', 'Harus setelah jam mulai.');
			if (data.date === today && data.end > data.start) {
				require(data.end > nowJakarta(), 'end', 'Jam ini sudah lewat.');
			}
		}
		require((QUOTAS as readonly string[]).includes(data.quota), 'quota', 'Pilih kuota pasien.');
	});

export type ScheduleForm = z.infer<typeof scheduleSchema>;
