// Patients asking to move a visit. Synthetic only, kept in memory.
import { addDays } from './clinicSchedules.ts';
import { PATIENTS } from './patients.ts';
import { todayJakarta } from '../../schemas/schedule.ts';

export type RequestStatus = 'menunggu' | 'disetujui' | 'ditolak';

type ScheduleRequest = {
	id: string;
	patientCode: string;
	visit: string;
	from: string;
	to: string;
	reason: string;
	status: RequestStatus;
};

const REQUESTS: ScheduleRequest[] = [
	{
		id: 'r-1',
		patientCode: 'P-0711A',
		visit: 'Evaluasi Pengobatan TB',
		from: addDays(todayJakarta(), 3),
		to: addDays(todayJakarta(), 5),
		reason: 'Ada keperluan keluarga di luar kota.',
		status: 'menunggu'
	},
	{
		id: 'r-2',
		patientCode: 'P-0707E',
		visit: 'Ambil obat TBC',
		from: addDays(todayJakarta(), 2),
		to: addDays(todayJakarta(), 1),
		reason: 'Obat akan habis lebih cepat.',
		status: 'menunggu'
	}
];

export const listRequests = () =>
	REQUESTS.map((item) => ({
		...item,
		name: PATIENTS.find((patient) => patient.code === item.patientCode)?.name ?? ''
	}));

export const pendingRequestCount = () =>
	REQUESTS.filter((item) => item.status === 'menunggu').length;

// An answer is final, so a second one is refused
export function answerRequest(id: string, status: 'disetujui' | 'ditolak'): boolean {
	const item = REQUESTS.find((request) => request.id === id);
	if (!item || item.status !== 'menunggu') return false;

	item.status = status;
	return true;
}
