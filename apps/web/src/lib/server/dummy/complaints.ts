// Complaints sent by patients or their companion. Synthetic only.
export type Complaint = {
	id: string;
	patientCode: string;
	time: string;
	status: 'perlu_validasi' | 'darurat' | 'selesai';
	filledBy: 'pasien' | 'pendamping';
	summary: string;
};

export const COMPLAINTS: Complaint[] = [
	{
		id: 'k-1',
		patientCode: 'P-0711A',
		time: '08:45',
		status: 'perlu_validasi',
		filledBy: 'pasien',
		summary: 'Pasien melaporkan batuk sudah lebih dua minggu.'
	},
	{
		id: 'k-2',
		patientCode: 'P-0707E',
		time: '08:45',
		status: 'darurat',
		filledBy: 'pendamping',
		summary: 'Pasien melaporkan batuk disertai darah pagi ini.'
	}
];

export const newComplaintCount = () =>
	COMPLAINTS.filter((item) => item.status !== 'selesai').length;
