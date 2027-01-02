<script lang="ts">
	import { Check } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { superForm, defaults } from 'sveltekit-superforms';
	import Panel from '#lib/components/patient/Panel.svelte';
	import RadioList from '#lib/components/patient/RadioList.svelte';
	import {
		cleanHealthData,
		COMPLAINTS,
		HISTORY,
		LAST_TAKEN,
		healthDataSchema,
		type HealthData
	} from '#lib/schemas/healthData.ts';

	type Props = {
		patientId: string;
		saved: HealthData | null;
		byCompanion: boolean;
		companion: boolean;
	};

	let { patientId, saved, byCompanion, companion }: Props = $props();

	import { zod4Client } from 'sveltekit-superforms/adapters';
	import { useScreening } from '#lib/queries/screening.ts';
	const save = useScreening();
	// Initialize once to preserve edits across background refetches.
	// svelte-ignore state_referenced_locally
	const initial = defaults(
		saved ?? { history: '', lastTaken: '', complaint: '', other: '' },
		zod4Client(healthDataSchema)
	);
	const { form, errors, submitting, enhance } = superForm(initial, {
		SPA: true,
		resetForm: false,
		validators: zod4Client(healthDataSchema),
		async onUpdate({ form }) {
			if (form.valid)
				await save.mutateAsync({ id: patientId, answers: form.data }).catch(() => undefined);
		}
	});

	const complete = $derived(healthDataSchema.safeParse($form).success);
	// Compared with what is stored, so undoing an edit disables the button again
	const changed = $derived(
		!saved || JSON.stringify(cleanHealthData($form)) !== JSON.stringify(cleanHealthData(saved))
	);

	const motion = $derived({ duration: prefersReducedMotion.current ? 0 : 220 });
</script>

<form method="POST" use:enhance>
	<Panel title={companion ? 'Isi Sesuai Pengalaman Pasien' : 'Isi Sesuai Pengalaman Anda'}>
		<RadioList
			name="history"
			legend="Pernah minum obat TBC sebelumnya?"
			options={HISTORY}
			bind:value={$form.history}
		/>

		{#if $form.history !== 'Belum pernah'}
			<div class="pt-4" transition:slide={motion}>
				<RadioList
					name="lastTaken"
					legend="Kapan terakhir minum obat TBC?"
					options={LAST_TAKEN}
					bind:value={$form.lastTaken}
				/>
			</div>
		{/if}

		<div class="pt-4">
			<RadioList
				name="complaint"
				legend="Keluhan yang dirasakan akhir-akhir ini"
				options={COMPLAINTS}
				bind:value={$form.complaint}
			/>
		</div>

		{#if $form.complaint === 'Lainnya'}
			<div class="pt-2 pl-[30px]" transition:slide={motion}>
				<input
					name="other"
					aria-label="Keluhan lainnya"
					aria-describedby="other-help"
					placeholder="Ketik keluhan"
					maxlength="200"
					bind:value={$form.other}
					class="h-[46px] w-full rounded-xl border-2 border-[#e5e5e5] px-3.5 text-sm transition-colors placeholder:text-neutral-500 focus:border-[#2f7791] focus:outline-none"
				/>
				<p id="other-help" class="pt-1 text-xs text-neutral-500">
					{$errors.other?.[0] ?? 'Isi keluhan yang dirasakan'}
				</p>
			</div>
		{/if}

		{#if saved && byCompanion}
			<p class="pt-3 text-center text-xs text-[#668efb]">Data diisi oleh pendamping</p>
		{/if}
	</Panel>

	{#if save.isError}<p role="alert">Data gagal disimpan. Coba lagi.</p>{/if}
	<div role="status">
		{#if saved && !changed}
			<p
				class="flex items-center justify-center gap-1.5 pt-3 text-sm font-medium text-primary"
				transition:slide={motion}
			>
				<Check size={16} /> Data tersimpan
			</p>
		{/if}
	</div>

	<button
		type="submit"
		disabled={!complete || !changed || $submitting}
		class="mt-8 h-[46px] w-full cursor-pointer rounded-full bg-[#2f7791] text-sm font-semibold text-white transition-colors disabled:cursor-default disabled:bg-[#f3f5f4] disabled:text-[#6b838d]"
	>
		{$submitting ? 'Menyimpan…' : 'Simpan Data'}
	</button>
</form>
