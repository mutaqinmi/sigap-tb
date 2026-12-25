<script lang="ts">
	import { Calendar, Clock } from '@lucide/svelte';
	import { untrack } from 'svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { enhance } from '$app/forms';
	import Button from '#lib/components/Button.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import FilePicker from '#lib/components/FilePicker.svelte';
	import { MTB_OPTIONS, QUANTITY_OPTIONS, RIFAMPICIN_OPTIONS } from '#lib/specimens.ts';

	type Props = {
		patientCode: string;
		supervisors: string[];
		defaults: { date: string; time: string };
		message?: string;
	};

	let { patientCode, supervisors, defaults, message }: Props = $props();

	const initial = untrack(() => defaults);
	let date = $state(initial.date);
	let time = $state(initial.time);
	let supervisor = $state('');
	let mtb = $state('');
	let quantity = $state('');
	let rifampicin = $state('');
	let file = $state<File | null>(null);
	let notes = $state('');
	let pending = $state(false);

	// Quantity and rifampicin only apply when the bacteria is detected
	const notDetected = $derived(mtb !== '' && mtb !== 'terdeteksi');
	$effect(() => {
		if (notDetected) quantity = rifampicin = '';
	});

	const duration = $derived(prefersReducedMotion.current ? 0 : 250);

	const longDate = $derived(
		date
			? new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
					new Date(date)
				)
			: 'Pilih tanggal'
	);

	function reset() {
		({ date, time } = defaults);
		supervisor = mtb = quantity = rifampicin = notes = '';
		file = null;
	}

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
		'relative mt-1.5 flex h-[46px] items-center justify-between rounded-[10px] border-2 border-[#e8e8e8] px-3.5 text-sm transition-colors focus-within:border-primary';
	const overlay = 'absolute inset-0 size-full cursor-pointer opacity-0';
</script>

<form
	method="POST"
	action="?/save"
	enctype="multipart/form-data"
	class="form"
	use:enhance={() => {
		pending = true;
		return async ({ result, update }) => {
			await update({ reset: false });
			pending = false;
			if (result.type === 'success') window.scrollTo({ top: 0, behavior: 'smooth' });
		};
	}}
>
	<section class="rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-[3px]">
		<h2 class="px-2.5 py-1.5 text-sm font-semibold">Input Hasil Pemeriksaan</h2>
		<div class="grid gap-4 rounded-[5px] border border-[#eaeaea] bg-white p-2.5">
			<label class="block">
				<span class={label}>ID Pasien</span>
				<input
					value={patientCode}
					disabled
					class="mt-1.5 h-[46px] w-full rounded-[10px] border-2 border-[#e8e8e8] bg-[#f2f2f2] px-3.5 text-sm text-neutral-400"
				/>
			</label>

			<label class="block">
				<span class={label}>Tanggal pemeriksaan</span>
				<span class={box}>
					{longDate}
					<Calendar size={20} class="text-neutral-400" />
					<input
						type="date"
						name="date"
						required
						bind:value={date}
						max={defaults.date}
						onclick={openPicker}
						class={overlay}
					/>
				</span>
			</label>

			<label class="block">
				<span class={label}>Waktu pemeriksaan</span>
				<span class={box}>
					{time ? time.replace(':', ' : ') : 'Pilih waktu'}
					<Clock size={20} class="text-neutral-400" />
					<input
						type="time"
						name="time"
						required
						bind:value={time}
						onclick={openPicker}
						class={overlay}
					/>
				</span>
			</label>

			<FieldSelect
				name="supervisor"
				label="Penanggungjawab lab"
				placeholder="Pilih dokter/penanggungjawab"
				options={supervisors.map((name) => ({ value: name, label: name }))}
				bind:value={supervisor}
			/>
			<FieldSelect
				name="mtb"
				label="Mycobacterium tuberculosis"
				options={MTB_OPTIONS}
				bind:value={mtb}
			/>
			<FieldSelect
				name="quantity"
				label="Kuantitas"
				hint="Hanya jika terdeteksi"
				options={QUANTITY_OPTIONS}
				disabled={notDetected}
				bind:value={quantity}
			/>
			<FieldSelect
				name="rifampicin"
				label="Resistensi rifampisin"
				hint="Hanya jika terdeteksi"
				options={RIFAMPICIN_OPTIONS}
				disabled={notDetected}
				bind:value={rifampicin}
			/>
			<FilePicker name="file" bind:file />

			<label class="block">
				<span class={label}>Catatan / Keterangan</span>
				<textarea
					name="notes"
					rows="4"
					maxlength="300"
					placeholder="Ketik..."
					bind:value={notes}
					class="mt-1.5 w-full resize-none rounded-[10px] border-2 border-[#e8e8e8] p-3.5 text-sm focus:border-primary focus:outline-none"
				></textarea>
			</label>
		</div>
	</section>

	{#if message}
		<p role="alert" transition:slide={{ duration }} class="pt-3 text-sm text-red-700">{message}</p>
	{/if}

	<Button type="submit" class="mt-7" disabled={pending}>Simpan dan Kirim</Button>
	<Button type="button" variant="outline" class="mt-3 border-2" disabled={pending} onclick={reset}>
		Reset
	</Button>
</form>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.form {
			animation: rise 0.35s ease-out backwards;
		}
	}
</style>