// Today's appointments at the facility of the Programer TB. Synthetic only.
import { PATIENTS } from './patients.ts';

const APPOINTMENTS = [
	{ patientCode: 'P-0712A', time: '09:30', purpose: 'Kontrol OAT Minggu 2', done: true },
	{ patientCode: 'P-0711A', time: '10:00', purpose: 'Evaluasi Efek Samping', done: false },
	{ patientCode: 'P-0710B', time: '10:30', purpose: 'Kontrol OAT Minggu 2', done: false },
	{ patientCode: 'P-0709C', time: '11:00', purpose: 'Evaluasi Efek Samping', done: false },
	{ patientCode: 'P-0708D', time: '11:00', purpose: 'Evaluasi Efek Samping', done: false },
	{ patientCode: 'P-0707E', time: '11:30', purpose: 'Ambil Obat TB', done: false }
];

export const todayAppointments = () =>
	APPOINTMENTS.map((item) => ({
		...item,
		name: PATIENTS.find((patient) => patient.code === item.patientCode)?.name ?? ''
	}));
