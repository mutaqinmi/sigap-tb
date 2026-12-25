import { error } from '@sveltejs/kit';
import QRCode from 'qrcode';
import { specimenTiming } from '#lib/server/dummy/specimens.ts';
import { CATEGORIES } from '#lib/specimens.ts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async ({ parent, params }) => {
	const { user } = await parent();
	const category = CATEGORIES.find((item) => item.value === params.category);
	if (user.role !== 'laboran' || !category) error(404, 'Halaman tidak ditemukan');

	// Same shape as the backend QR text, with the patient code standing in for the specimen id
	const content = `SIGAP-TB:${category.value.toUpperCase()}:${params.patient}`;

	return {
		...specimenTiming(params.patient, params.category),
		patientCode: params.patient,
		categoryLabel: category.label,
		qr: await QRCode.toDataURL(content, { margin: 1, width: 480 })
	};
};