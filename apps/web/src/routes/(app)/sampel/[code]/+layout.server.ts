import { error } from '@sveltejs/kit';
import QRCode from 'qrcode';
import { findByCode, specimenTiming } from '#lib/server/dummy/specimens.ts';
import { specimenQrText } from '#lib/qr.ts';
import { CATEGORIES, periodLabel } from '#lib/specimens.ts';
import type { LayoutServerLoad } from './$types';

export const load: LayoutServerLoad = async ({ parent, params }) => {
	const { user } = await parent();
	const specimen = findByCode(params.code);
	if (user.role !== 'laboran' || !specimen) error(404, 'Halaman tidak ditemukan');

	return {
		...specimenTiming(specimen),
		categoryLabel: CATEGORIES.find((item) => item.value === specimen.category)!.label,
		periodLabel: periodLabel(specimen),
		code: specimen.code,
		qr: await QRCode.toDataURL(specimenQrText(specimen.code), { margin: 1, width: 480 })
	};
};
