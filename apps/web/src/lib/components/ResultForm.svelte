<script lang="ts">
	import { Calendar, Clock } from '@lucide/svelte';
	import { onMount, untrack } from 'svelte';
	import { page } from '$app/state';
	import { writable } from 'svelte/store';
	import { api, type Schema } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import { todayJakarta, nowJakarta } from '#lib/schemas/schedule.ts';
	import type { LabRecord } from '#lib/queries/lab.ts';

	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import FieldError from '#lib/components/FieldError.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import FilePicker from '#lib/components/FilePicker.svelte';
	import { assayFields, resultSchema } from '#lib/schemas/result.ts';
	import { QUANTITY_OPTIONS, RIFAMPICIN_OPTIONS } from '#lib/specimens.ts';

	let {
		record,
		username,
		ondone
	}: { record: LabRecord; username: string; ondone: (uploadFailed: boolean) => void } = $props();
	const today = todayJakarta();
	const initial = {
		date: today,
		time: nowJakarta(),
		outcome: '',
		supervisor: '',
		quantity: '',
		rifampicin: '',
		notes: '',
		file: undefined as File | undefined
	};
	const form = writable({ ...initial });
	const errors = writable<Partial<Record<keyof typeof initial, string[]>>>({});
	const tcm = $derived(record.item.test_method === 'tcm');
	const detected = $derived($form.outcome === 'positif');
	const outcomes = [
		{ value: 'positif', label: 'Terdeteksi' },
		{ value: 'negatif', label: 'Tidak Terdeteksi' },
		{ value: 'invalid', label: 'Invalid' },
		{ value: 'error', label: 'Error' },
		{ value: 'no_result', label: 'No Result' }
	];
	const draftKey = untrack(() => `${username}:result:${page.url.pathname}`);

	let restored = $state(false);
	let confirmReset = $state(false);
	let sent = false;

	const save = useWrite(
		async ({ body, file }: { body: Schema['TestResultCreate']; file?: File }) => {
			const { data } = await api.post<Schema['TestResultRead']>('/test-results', body);
			let uploadFailed = false;
			if (file) {
				const attachment = new FormData();
				attachment.append('file', file);
				try {
					await api.post('/test-results/' + data.id + '/attachments', attachment);
				} catch {
					// The result is committed. Retry only the attachment from the saved result.
					uploadFailed = true;
				}
			}
			if (body.technical_outcome === 'valid' && !uploadFailed) {
				try {
					await api.post('/reports/drafts', { test_result_id: data.id });
				} catch {
					// The committed result can be used to retry draft creation.
				}
			}
			sent = true;
			dropDraft(draftKey);
			ondone(uploadFailed);
		},
		'specimens',
		'dashboard',
		'reports'
	);
	function submit(event: SubmitEvent) {
		event.preventDefault();
		if (save.isPending || !record.item.test_method) return;
		const parsed = resultSchema.safeParse($form);
		if (!parsed.success) {
			$errors = parsed.error.flatten().fieldErrors;
			return;
		}
		const {
			date,
			time,
			outcome,
			quantity: amount,
			rifampicin: resistance,
			notes,
			file
		} = parsed.data;
		$errors = {};
		const { item, result } = record;
		const body: Schema['TestResultCreate'] = {
			specimen_id: item.id,
			exam_date: date,
			exam_time: time,
			method: tcm ? 'tcm' : 'bta',
			previous_attempt_id: result?.id ?? null,
			reviewer_id: $form.supervisor || null,
			...assayFields({ outcome, quantity: amount, rifampicin: resistance }, tcm),
			notes: notes.trim() || null
		};
		save.mutate({ body, file });
	}
	const FIELDS = [
		'date',
		'time',
		'supervisor',
		'outcome',
		'quantity',
		'rifampicin',
		'notes'
	] as const;
	const dirty = () => Boolean($form.file) || FIELDS.some((name) => $form[name] !== initial[name]);

	onMount(() => {
		const draft = readDraft<typeof $form>(draftKey);
		if (!draft) return;
		$form = { ...draft };
		restored = true;
	});

	function clear() {
		dropDraft(draftKey);
		$form = { ...initial };
		$errors = {};
		save.reset();
		// A new file is not part of the data that reset() restores
		$form.file = undefined;
		restored = false;
		confirmReset = false;
	}

	const longDate = $derived(
		$form.date
			? new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
					new Date($form.date)
				)
			: 'Pilih tanggal'
	);

	// Opens the native picker while the text keeps the designed format
	function openPicker(event: MouseEvent) {
		try {
			(event.currentTarget as HTMLInputElement).showPicker();
		} catch {
			// Older browsers still allow typing in the field
		}
	}

	const label = 'text-xs font-semibold text-neutral-500 uppercase';
	const box =
		'relative mt-1.5 flex h-[46px] items-center justify-between rounded-[10px] border-2 px-3.5 text-sm transition-colors focus-within:border-primary';
	const line = (error?: string[]) => (error ? 'border-red-600' : 'border-[#e8e8e8]');
	const overlay = 'absolute inset-0 size-full cursor-pointer opacity-0';
</script>

<form onsubmit={submit} class="form flex flex-1 flex-col">
	<div class="pb-6">
		{#if restored}
			<div class="mb-3"><DraftNotice onremove={clear} /></div>
		{/if}
		<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
			<h2 class="px-2.5 py-1.5 text-sm font-semibold">Input Hasil Pemeriksaan</h2>
			<div class="grid gap-4 rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
				<div class="block">
					<span class={label}>ID Pasien</span>
					<span
						class="mt-1.5 flex min-h-11.5 items-center rounded-[10px] border-2 border-[#e8e8e8] bg-[#f2f2f2] px-3.5 text-sm wrap-anywhere text-neutral-600"
					>
						{record.patientCode}
					</span>
				</div>

				<label class="block">
					<span class={label}>Tanggal pemeriksaan</span>
					<span class={[box, line($errors.date)]} data-invalid={$errors.date ? '' : undefined}>
						{longDate}
						<Calendar size={20} class="text-neutral-400" />
						<input
							type="date"
							name="date"
							bind:value={$form.date}
							max={today}
							onclick={openPicker}
							class={overlay}
						/>
					</span>
					<FieldError errors={$errors.date} />
				</label>

				<label class="block">
					<span class={label}>Waktu pemeriksaan</span>
					<span class={[box, line($errors.time)]} data-invalid={$errors.time ? '' : undefined}>
						{$form.time ? $form.time.replace(':', ' : ') : 'Pilih waktu'}
						<Clock size={20} class="text-neutral-400" />
						<input
							type="time"
							name="time"
							bind:value={$form.time}
							onclick={openPicker}
							class={overlay}
						/>
					</span>
					<FieldError errors={$errors.time} />
				</label>

				<FieldSelect
					name="supervisor"
					label="Penanggungjawab lab"
					placeholder="Pilih penanggungjawab"
					options={(record.check.reviewers ?? []).map((r) => ({ value: r.id, label: r.full_name }))}
					bind:value={$form.supervisor}
				/>
				<FieldSelect
					name="outcome"
					label="Mycobacterium tuberculosis"
					options={outcomes}
					error={$errors.outcome}
					bind:value={$form.outcome}
				/>
				<div>
					<FilePicker
						name="file"
						error={$errors.file}
						bind:file={() => $form.file ?? null, (value) => ($form.file = value ?? undefined)}
					/>
				</div>
				{#if tcm}
					<FieldSelect
						name="quantity"
						label="Kuantitas"
						hint="Hanya jika terdeteksi"
						disabled={!detected}
						options={QUANTITY_OPTIONS}
						error={$errors.quantity}
						bind:value={$form.quantity}
					/>
					<FieldSelect
						name="rifampicin"
						label="Resistensi rifampisin"
						hint="Hanya jika terdeteksi"
						disabled={!detected}
						options={RIFAMPICIN_OPTIONS}
						error={$errors.rifampicin}
						bind:value={$form.rifampicin}
					/>{/if}

				<label class="block">
					<span class={label}>Catatan / Keterangan</span>
					<textarea
						name="notes"
						rows="4"
						maxlength="300"
						placeholder="Ketik..."
						bind:value={$form.notes}
						class="mt-1.5 w-full resize-none rounded-[10px] border-2 border-[#e8e8e8] p-3.5 text-sm focus:border-primary focus:outline-none"
					></textarea>
				</label>
			</div>
		</section>

		{#if save.isError}
			<p role="alert" class="pt-3 text-sm text-red-700">
				Hasil gagal disimpan. Periksa isian dan coba lagi.
			</p>
		{/if}
	</div>

	<Button type="submit" disabled={save.isPending || !record.item.test_method}>
		Simpan dan Kirim
	</Button>
	<Button
		type="button"
		variant="outline"
		class="mt-3"
		disabled={save.isPending}
		onclick={() => (dirty() ? (confirmReset = true) : clear())}
	>
		Reset
	</Button>
</form>

<LeaveGuard
	active={() => !sent && dirty()}
	onsave={() => saveDraft(draftKey, { ...$form })}
	ondiscard={() => dropDraft(draftKey)}
/>

<Dialog open={confirmReset} label="Kosongkan isian?" onclose={() => (confirmReset = false)}>
	<h2 class="text-lg font-bold">Kosongkan isian?</h2>
	<p class="mt-1 text-sm text-muted">Perubahan pada formulir hasil ini akan hilang.</p>
	<Button class="mt-5" onclick={() => (confirmReset = false)}>Batal</Button>
	<Button variant="outline" class="mt-3 border-2" onclick={clear}>Kosongkan</Button>
</Dialog>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.form {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
