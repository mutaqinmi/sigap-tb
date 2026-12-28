<script lang="ts">
	import { Check } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { superForm, type Infer, type SuperValidated } from 'sveltekit-superforms';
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
		data: SuperValidated<Infer<typeof healthDataSchema>>;
		saved: HealthData | null;
		byCompanion: boolean;
	};

	let { data, saved, byCompanion }: Props = $props();

	// superForm takes the initial value once and tracks the form itself
	// svelte-ignore state_referenced_locally
	const { form, errors, submitting, enhance } = superForm(data, { resetForm: false });

	const complete = $derived(healthDataSchema.safeParse($form).success);
	// Compared with what is stored, so undoing an edit disables the button again
	const changed = $derived(
		!saved || JSON.stringify(cleanHealthData($form)) !== JSON.stringify(cleanHealthData(saved))
	);

	const motion = $derived({ duration: prefersReducedMotion.current ? 0 : 220 });
</script>

<form method="POST" use:enhance>
	<Panel title="Isi Sesuai Pengalaman Anda">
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
