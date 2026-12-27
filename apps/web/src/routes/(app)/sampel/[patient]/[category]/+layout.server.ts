import { error } from '@sveltejs/kit';
import QRCode from 'qrcode';
import { findSpecimen, specimenTiming } from '#lib/server/dummy/specimens.ts';
import { specimenQrText } from '#lib/qr.ts';
import { CATEGORIES } from '#lib/specimens.ts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async ({ parent, params }) => {
	const { user } = await parent();
	const category = CATEGORIES.find((item) => item.value === params.category);
	if (user.role !== 'laboran' || !category) error(404, 'Halaman tidak ditemukan');

	const specimen = findSpecimen(params.patient, params.category);
	if (!specimen) error(404, 'Halaman tidak ditemukan');

	return {
		...specimenTiming(params.patient, params.category),
		patientCode: params.patient,
		categoryLabel: category.label,
		code: specimen.code,
		qr: await QRCode.toDataURL(specimenQrText(specimen.code), { margin: 1, width: 480 })
	};
};
