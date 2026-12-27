import { fail, redirect } from '@sveltejs/kit';
import { resolve } from '$app/paths';
import { message, setError, superValidate } from 'sveltekit-superforms';
import { zod4 } from 'sveltekit-superforms/adapters';
import { resultSchema } from '#lib/schemas/result.ts';
import { requireSpecimen } from '#lib/server/dummy/specimens.ts';
import { LAB_SUPERVISORS } from '#lib/server/dummy/staff.ts';
import {
	needsCheck,
	QUANTITY_OPTIONS,
	RIFAMPICIN_OPTIONS,
	type SpecimenStatus
} from '#lib/specimens.ts';
import type { Actions, PageServerLoad } from './$types';

export const load: PageServerLoad = async ({ cookies, params, url }) => {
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

	const saved = specimen.result;
	const defaults = local(saved?.examinedAt ?? Date.now());

	return {
		specimen: { ...specimen },
		supervisors: LAB_SUPERVISORS,
		today: local(Date.now()).date,
		savedFile: saved?.fileName,
		resultForm: await superValidate(
			{
				date: defaults.date,
				time: defaults.time,
				supervisor: saved?.supervisor ?? '',
				quantity: saved?.quantity ?? '',
				rifampicin: saved?.rifampicin ?? '',
				notes: saved?.notes ?? ''
			},
			zod4(resultSchema),
			{ errors: false }
		)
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
	const form = await superValidate(request, zod4(resultSchema));
	if (specimen.status !== 'diuji') {
		return message(form, 'Status sampel sudah berubah. Muat ulang halaman.', { status: 409 });
	}
	const { date, time, supervisor, quantity, rifampicin, file, notes } = form.data;

	if (!LAB_SUPERVISORS.includes(supervisor)) {
		return setError(form, 'supervisor', 'Penanggungjawab lab wajib dipilih.');
	}
	if (quantity && !has(QUANTITY_OPTIONS, quantity)) {
		return setError(form, 'quantity', 'Pilihan tidak dikenal.');
	}
	if (rifampicin && !has(RIFAMPICIN_OPTIONS, rifampicin)) {
		return setError(form, 'rifampicin', 'Pilihan tidak dikenal.');
	}

	const examinedAt = Date.parse(`${date}T${time}:00+07:00`);
	// The form has minute precision, so the collection time is rounded down to match
	const collectedAt = Math.floor(specimen.collectedAt / 60000) * 60000;
	if (!(examinedAt >= collectedAt && examinedAt <= Date.now())) {
		return setError(
			form,
			'time',
			'Harus setelah pengambilan sampel dan tidak boleh di masa depan.'
		);
	}

	// An empty report must never be sent
	const fileName = file?.size ? file.name : specimen.result?.fileName;
	if (!fileName && !quantity && !notes.trim()) {
		return setError(form, 'file', 'Unggah PDF hasil alat, isi kuantitas, atau tulis catatan.');
	}

	// Only the file name is kept until there is an API to store the file
	specimen.result = {
		examinedAt,
		supervisor,
		quantity: quantity || undefined,
		rifampicin: rifampicin || undefined,
		fileName,
		notes: notes.trim() || undefined
	};
	// The status stays until the draft is signed
	redirect(303, resolve('/(app)/sampel/[patient]/[category]/draf', params));
};

export const actions: Actions = {
	save,
	process: advance('layak', 'proses_uji'),
	finish: advance('proses_uji', 'diuji')
};
