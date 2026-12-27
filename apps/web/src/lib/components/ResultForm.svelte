<script lang="ts">
	import { Calendar, Clock } from '@lucide/svelte';
	import { untrack } from 'svelte';
	import { superForm, type Infer, type SuperValidated } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import FieldError from '#lib/components/FieldError.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import FilePicker from '#lib/components/FilePicker.svelte';
	import { resultSchema } from '#lib/schemas/result.ts';
	import { QUANTITY_OPTIONS, RIFAMPICIN_OPTIONS } from '#lib/specimens.ts';

	type Props = {
		data: SuperValidated<Infer<typeof resultSchema>>;
		patientId: string;
		supervisors: string[];
		today: string;
		savedFile?: string;
	};

	let { data, patientId, supervisors, today, savedFile }: Props = $props();

	const { form, errors, message, submitting, enhance, reset } = superForm(
		untrack(() => data),
		{ validators: zod4Client(resultSchema), resetForm: false }
	);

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

<form
	method="POST"
	action="?/save"
	enctype="multipart/form-data"
	class="form flex flex-1 flex-col"
	use:enhance
>
	<div class="pb-6">
		<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
			<h2 class="px-2.5 py-1.5 text-sm font-semibold">Input Hasil Pemeriksaan</h2>
			<div class="grid gap-4 rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
				<label class="block">
					<span class={label}>ID Pasien</span>
					<input
						value={patientId}
						disabled
						class="mt-1.5 h-11.5 w-full rounded-[10px] border-2 border-[#e8e8e8] bg-[#f2f2f2] px-3.5 text-sm text-neutral-400"
					/>
				</label>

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
					placeholder="Pilih dokter/penanggungjawab"
					options={supervisors.map((name) => ({ value: name, label: name }))}
					error={$errors.supervisor}
					bind:value={$form.supervisor}
				/>
				<div>
					<FilePicker
						name="file"
						error={$errors.file}
						bind:file={() => $form.file ?? null, (value) => ($form.file = value ?? undefined)}
					/>
					{#if savedFile && !$form.file}
						<p class="mt-1 text-xs break-all text-neutral-400 italic">
							Tersimpan: {savedFile}. Unggah file baru untuk mengganti.
						</p>
					{/if}
				</div>
				<FieldSelect
					name="quantity"
					label="Kuantitas"
					hint="Hanya jika terdeteksi"
					options={QUANTITY_OPTIONS}
					error={$errors.quantity}
					bind:value={$form.quantity}
				/>
				<FieldSelect
					name="rifampicin"
					label="Resistensi rifampisin"
					hint="Hanya jika terdeteksi"
					options={RIFAMPICIN_OPTIONS}
					error={$errors.rifampicin}
					bind:value={$form.rifampicin}
				/>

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

		{#if $message}
			<p role="alert" class="pt-3 text-sm text-red-700">{$message}</p>
		{/if}
	</div>

	<BottomBar>
		<Button
			type="button"
			variant="outline"
			class="w-1/3! shrink-0 border-2"
			disabled={$submitting}
			onclick={() => reset()}
		>
			Reset
		</Button>
		<Button type="submit" disabled={$submitting}>Simpan dan Kirim</Button>
	</BottomBar>
</form>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.form {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>
