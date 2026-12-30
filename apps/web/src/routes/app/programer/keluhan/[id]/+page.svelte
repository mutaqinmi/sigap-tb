<script lang="ts">
	import { Sparkles } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { complaintStatus } from '#lib/complaints.ts';
	import type { PageProps } from './$types';

	const CHOICES = {
		periksa: { label: 'Perlu periksa', tone: 'bg-primary hover:bg-primary-hover' },
		darurat: { label: 'Gawat darurat', tone: 'bg-[#c2451f] hover:bg-[#a93a18]' }
	};

	let { data }: PageProps = $props();

	let chosen = $state<keyof typeof CHOICES>();
	let sending = $state(false);

	const complaint = $derived(data.complaint);
	const status = $derived(complaintStatus(complaint));
</script>

<svelte:head><title>Detail Keluhan · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
	<PageHeader title="Detail Keluhan" back={resolve('/app/programer/keluhan')} />

	<div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1">
		<h2 class="text-xl font-semibold text-primary">ID {complaint.patientCode}</h2>
		<span class={['rounded-full px-2.5 py-0.5 text-xs font-semibold', status.tone]}>
			{status.label}
		</span>
		{#if complaint.filledBy === 'pendamping'}
			<span class="rounded-full bg-surface px-2.5 py-0.5 text-xs font-semibold">Pendamping</span>
		{/if}
	</div>
	<a
		href={resolve('/app/programer/pasien/[code]', { code: complaint.patientCode })}
		class="flex min-h-11 w-fit items-center text-sm text-muted underline underline-offset-2"
	>
		{complaint.name}
	</a>

	<section class="mb-6 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
		<div class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5">
			<h3 class="text-sm font-semibold">Ringkasan Keluhan</h3>
			<span
				class="flex items-center gap-1 rounded-full bg-[#eaeefc] px-2.5 py-0.5 text-xs font-semibold text-[#2e47b5]"
			>
				<Sparkles size={14} /> Disusun agent
			</span>
		</div>
		<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5 text-sm leading-6">
			<p>{complaint.detail}</p>
			<p class="mt-6 text-[#2e47b5]">Sumber: Pedoman Kemenkes 2025</p>
		</div>
	</section>

	<BottomBar>
		<div class="grid w-full gap-3">
			{#if complaint.decision}
				<p role="status" class="text-center text-sm font-semibold">
					Keputusan tersimpan: {CHOICES[complaint.decision].label}
				</p>
				{#if complaint.decision === 'periksa'}
					<a
						href={resolve('/app/programer/jadwal')}
						class="flex h-12 items-center justify-center rounded-full bg-primary text-sm font-bold text-white"
					>
						Lihat Jadwal
					</a>
				{/if}
			{:else}
				<p class="text-center text-xs font-semibold">
					Pilih keputusan dokter di bawah ini jika diperlukan.
				</p>
				<Button variant="outline" onclick={() => (chosen = 'periksa')}>Perlu periksa</Button>
				<Button class="bg-[#c2451f]! hover:bg-[#a93a18]!" onclick={() => (chosen = 'darurat')}>
					Gawat darurat
				</Button>
			{/if}
		</div>
	</BottomBar>
</div>

<Dialog open={Boolean(chosen)} label="Konfirmasi keputusan" onclose={() => (chosen = undefined)}>
	{#if chosen}
		<h2 class="text-lg font-bold">{CHOICES[chosen].label}?</h2>
		<p class="mt-1 text-sm text-muted">
			Keputusan untuk ID {complaint.patientCode} tidak bisa diubah setelah disimpan.
		</p>
		<form
			method="POST"
			action="?/decide"
			use:enhance={() => {
				sending = true;
				return async ({ update }) => {
					await update();
					sending = false;
					chosen = undefined;
				};
			}}
		>
			<input type="hidden" name="decision" value={chosen} />
			<button
				type="submit"
				disabled={sending}
				class={[
					'mt-5 h-12 w-full cursor-pointer rounded-full text-sm font-bold text-white disabled:opacity-60',
					CHOICES[chosen].tone
				]}
			>
				Ya, Simpan
			</button>
		</form>
		<Button variant="outline" class="mt-3 border-2" onclick={() => (chosen = undefined)}>
			Batal
		</Button>
	{/if}
</Dialog>
