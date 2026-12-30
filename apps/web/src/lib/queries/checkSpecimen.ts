import { api } from '#lib/api.ts';

export type SpecimenDetail = {
	id: string;
	qr_code: string;
	patient_id: string;
	status: string;
	test_method: string | null;
	collected_at: string;
	storage_method: string | null;
	storage_deadline_at: string | null;
	lab_received_at: string | null;
	origin_cluster_id: string | null;
	examining_cluster_id: string | null;
	notes: string | null;
	category: string | null;
};

export async function checkSpecimen(qrCode: string): Promise<SpecimenDetail> {
	const response = await api.get<SpecimenDetail>(
		`/specimens/${encodeURIComponent(qrCode.trim().toUpperCase())}`
	);
	return response.data;
}
