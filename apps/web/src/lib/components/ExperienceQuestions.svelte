<script lang="ts">
	import { Info } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';

	type Answers = { tb_history: string; tb_last: string; complaint: string };

	let { answers = $bindable() }: { answers: Answers } = $props();

	const HISTORY = [
		'Belum pernah',
		'Pernah, sampai selesai',
		'Pernah, berhenti di tengah',
		'Sedang minum'
	];
	const LAST = ['Kurang dari 5 tahun lalu', '5 tahun atau lebih', 'Tidak ingat'];
	const COMPLAINTS = [
		'Tidak ada',
		'Batuk 2 minggu atau lebih',
		'Batuk darah',
		'Demam',
		'Keringat dingin di malam hari',
		'Berat badan turun',
		'Sesak napas',
		'Lainnya'
	];

	const duration = $derived(prefersReducedMotion.current ? 0 : 200);
	const caption = 'text-xs font-semibold uppercase text-muted';
</script>

{#snippet group(name: keyof Answers, legend: string, options: string[])}
	<fieldset>
		<legend class={caption}>{legend}</legend>
		{#each options as option (option)}
			<label class="flex min-h-9 items-center gap-2.5 text-sm">
				<input
					type="radio"
					{name}
					value={option}
					required
					bind:group={answers[name]}
					class="size-4 shrink-0 accent-primary"
				/>
				{option}
			</label>
		{/each}
	</fieldset>
{/snippet}

<p
	class="inline-flex items-center gap-1.5 justify-self-start rounded-full border border-blue-400 px-3 py-1 text-xs font-semibold text-blue-600"
>
	<Info size={14} /> Lakukan verifikasi ulang ke pasien
</p>

{@render group('tb_history', 'Pernah minum obat TBC sebelumnya?', HISTORY)}

<!-- The design asks this only when the patient has taken the medicine before -->
{#if answers.tb_history && answers.tb_history !== 'Belum pernah'}
	<div transition:slide={{ duration }}>
		{@render group('tb_last', 'Kapan terakhir minum obat TBC?', LAST)}
	</div>
{/if}

<div>
	{@render group('complaint', 'Keluhan yang dirasakan akhir-akhir ini', COMPLAINTS)}
	{#if answers.complaint === 'Lainnya'}
		<input
			transition:slide={{ duration }}
			name="complaint_other"
			required
			maxlength="200"
			aria-label="Keluhan lainnya"
			placeholder="Tulis keluhan"
			class="mt-1 h-11 w-full rounded-field border border-line px-3.5 text-sm focus:border-primary focus:outline-none"
		/>
	{/if}
</div>
