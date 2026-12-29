// Complaints sent by patients or their companion. Synthetic only, kept in memory.
import { PATIENTS } from './patients.ts';

export type Decision = 'periksa' | 'darurat';

export type Complaint = {
	id: string;
	patientCode: string;
	time: string;
	// Flagged as urgent by the agent; the doctor still has to decide
	urgent: boolean;
	filledBy: 'pasien' | 'pendamping';
	summary: string;
	detail: string;
	decision?: Decision;
};

const COMPLAINTS: Complaint[] = [
	{
		id: 'k-1',
		patientCode: 'P-0711A',
		time: '08:45',
		urgent: false,
		filledBy: 'pasien',
		summary: 'Pasien melaporkan batuk sudah lebih dua minggu.',
		detail:
			'Pasien melaporkan batuk lebih dari dua minggu yang memberat pada malam hari, disertai demam ringan dan keringat malam. Nafsu makan menurun sejak 4 hari terakhir. Kepatuhan minum obat tercatat 5 dari 7 hari.'
	},
	{
		id: 'k-2',
		patientCode: 'P-0707E',
		time: '08:45',
		urgent: true,
		filledBy: 'pendamping',
		summary: 'Pasien melaporkan batuk disertai darah pagi ini.',
		detail:
			'Pasien melaporkan batuk disertai darah pagi ini. Batuk sudah berlangsung lebih dari dua minggu dan badan terasa lemas.'
	}
];

const withName = (item: Complaint) => ({
	...item,
	name: PATIENTS.find((patient) => patient.code === item.patientCode)?.name ?? ''
});

export const listComplaints = () => COMPLAINTS.map(withName);

export function findComplaint(id: string) {
	const item = COMPLAINTS.find((complaint) => complaint.id === id);
	return item && withName(item);
}

// A decision is final, so a second one is refused
export function decideComplaint(id: string, decision: Decision): boolean {
	const item = COMPLAINTS.find((complaint) => complaint.id === id);
	if (!item || item.decision) return false;

	item.decision = decision;
	return true;
}

export const newComplaintCount = () => COMPLAINTS.filter((item) => !item.decision).length;
