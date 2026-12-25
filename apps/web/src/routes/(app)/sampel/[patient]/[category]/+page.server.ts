import { fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { LAB_SUPERVISORS } from '#lib/server/dummy/staff.ts';
import {
	MTB_OPTIONS,
	needsCheck,
	QUANTITY_OPTIONS,
	RESULT_FILE,
	RIFAMPICIN_OPTIONS,
	type SpecimenStatus
} from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = ({ cookies, params, url }) => {
	const specimen = requireSpecimen(cookies, params.patient, params.category);
	// The design shows this screen only after the eligibility check
	if (needsCheck(specimen.status)) {
		redirect(303, resolve('/(app)/sampel/[patient]/[category]/kelayakan', params));
	}

	// Once a result exists this sample is shown as a report, unless the draft is being edited
	const editing = specimen.status === 'diuji' && url.searchParams.has('sunting');
	if (specimen.result && !editing) {
		redirect(303, resolve('/(app)/sampel/[patient]/[category]/draf', params));
	}

	// Date and time in the facility's local time, as the form inputs expect them
	const local = (value: number) => {
		const [date, time] = new Intl.DateTimeFormat('sv-SE', {
			dateStyle: 'short',
			timeStyle: 'short',
			timeZone: 'Asia/Jakarta'
		})
			.format(value)
			.split(' ');
		return { date, time };
	};

	return {
		specimen: { ...specimen },
		supervisors: LAB_SUPERVISORS,
		today: local(Date.now()).date,
		examDefaults: local(specimen.result?.examinedAt ?? Date.now()),
		saved: specimen.result ? { ...specimen.result } : undefined
	};
};

function advance(from: SpecimenStatus, to: SpecimenStatus): Actions[string] {
	return ({ cookies, params }) => {
		const specimen = requireSpecimen(cookies, params.patient, params.category);
		if (specimen.status !== from) {
			return fail(409, { message: 'Status sampel sudah berubah. Muat ulang halaman.' });
		}
		specimen.status = to;
		if (to === 'proses_uji') specimen.startedAt = Date.now();
	};
}

const has = (options: { value: string }[], value: string) =>
	options.some((option) => option.value === value);

const save: Actions[string] = async ({ cookies, params, request }) => {
	const specimen = requireSpecimen(cookies, params.patient, params.category);
	if (specimen.status !== 'diuji') {
		return fail(409, { message: 'Status sampel sudah berubah. Muat ulang halaman.' });
	}

	const form = await request.formData();
	const text = (name: string) => {
		const value = form.get(name);
		return typeof value === 'string' ? value.trim() : '';
	};

	const supervisor = text('supervisor');
	const mtb = text('mtb');
	const detected = mtb === 'terdeteksi';
	const quantity = detected ? text('quantity') : '';
	const rifampicin = detected ? text('rifampicin') : '';

	if (
		!LAB_SUPERVISORS.includes(supervisor) ||
		!has(MTB_OPTIONS, mtb) ||
		(detected && (!has(QUANTITY_OPTIONS, quantity) || !has(RIFAMPICIN_OPTIONS, rifampicin)))
	) {
		return fail(400, { message: 'Lengkapi semua isian hasil pemeriksaan.' });
	}

	const examinedAt = Date.parse(`${text('date')}T${text('time')}:00+07:00`);
	// The form has minute precision, so the collection time is rounded down to match
	const collectedAt = Math.floor(specimen.collectedAt / 60000) * 60000;
	if (!(examinedAt >= collectedAt && examinedAt <= Date.now())) {
		return fail(400, {
			message: 'Waktu pemeriksaan harus setelah pengambilan sampel dan tidak di masa depan.'
		});
	}

	const file = form.get('file');
	const attached = file instanceof File && file.size > 0 ? file : null;
	if (
		attached &&
		(!RESULT_FILE.types.includes(attached.type) || attached.size > RESULT_FILE.maxMb * 1024 * 1024)
	) {
		return fail(400, {
			message: `File harus PDF, PNG, atau JPG maksimal ${RESULT_FILE.maxMb} MB.`
		});
	}

	// Only the file name is kept until there is an API to store the file
	specimen.result = {
		examinedAt,
		supervisor,
		mtb,
		quantity: quantity || undefined,
		rifampicin: rifampicin || undefined,
		// Editing without a new upload keeps the earlier file
		fileName: attached?.name ?? specimen.result?.fileName,
		notes: text('notes').slice(0, 300) || undefined
	};
	// The status stays until the draft is signed
	redirect(303, resolve('/(app)/sampel/[patient]/[category]/draf', params));
};

export const actions: Actions = {
	save,
	process: advance('layak', 'proses_uji'),
	finish: advance('proses_uji', 'diuji')
};
