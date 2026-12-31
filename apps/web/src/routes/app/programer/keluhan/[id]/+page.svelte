<script lang="ts">
	import { useTriage } from '#lib/queries/mutations.ts';
	import { resolve } from '$app/paths';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { complaintStatus } from '#lib/complaints.ts';
	import type { PageProps } from './$types';

	const CHOICES = {
		rendah: { label: 'Rendah', tone: 'bg-primary' },
		sedang: { label: 'Sedang', tone: 'bg-primary' },
		tinggi: { label: 'Tinggi', tone: 'bg-primary hover:bg-primary-hover' },
		darurat: { label: 'Gawat darurat', tone: 'bg-[#c2451f] hover:bg-[#a93a18]' }
	};

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { complaint as detailQuery } from '#lib/queries/complaint.ts';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => detailQuery(route.user, params));
	const data = $derived(query.data!);

	let chosen = $state<keyof typeof CHOICES>();
	const triage = useTriage();

	const complaint = $derived(data.complaint);
	const status = $derived(complaintStatus(complaint));
</script>

<svelte:head><title>Detail Keluhan · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
		<PageHeader title="Detail Keluhan" back={resolve('/app/programer/keluhan')} />

		<div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1">
			<h2 class="text-xl font-semibold text-primary">{complaint.name}</h2>
			<span class={['rounded-full px-2.5 py-0.5 text-xs font-semibold', status.tone]}>
				{status.label}
			</span>
		</div>
		<a
			href={resolve('/app/programer/pasien/[code]', { code: complaint.patientId })}
			class="flex min-h-11 w-fit items-center text-sm text-muted underline underline-offset-2"
		>
			Lihat data pasien
		</a>

		<section class="mb-6 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
			<div class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5">
				<h3 class="text-sm font-semibold">Keluhan</h3>
			</div>
			<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5 text-sm leading-6">
				<p>{complaint.detail}</p>
			</div>
		</section>

		<BottomBar>
			<div class="grid w-full gap-3">
				{#if complaint.decision}
					<p role="status" class="text-center text-sm font-semibold">
						Keputusan tersimpan: {CHOICES[complaint.decision].label}
					</p>
				{:else}
					<p class="text-center text-xs font-semibold">Pilih tingkat triase</p>
					<div class="grid grid-cols-2 gap-2">
						{#each Object.keys(CHOICES) as level (level)}
							<Button variant="outline" onclick={() => (chosen = level as keyof typeof CHOICES)}>
								{CHOICES[level as keyof typeof CHOICES].label}
							</Button>
						{/each}
					</div>
				{/if}
			</div>
		</BottomBar>
	</div>

	<Dialog open={Boolean(chosen)} label="Konfirmasi keputusan" onclose={() => (chosen = undefined)}>
		{#if chosen}
			<h2 class="text-lg font-bold">{CHOICES[chosen].label}?</h2>
			<p class="mt-1 text-sm text-muted">
				Simpan tingkat triase untuk {complaint.name}?
			</p>
			<form
				onsubmit={(event) => {
					event.preventDefault();
					if (chosen)
						triage.mutate(
							{ id: params.id, level: chosen },
							{ onSuccess: () => (chosen = undefined) }
						);
				}}
			>
				{#if triage.isError}<p role="alert">Triase gagal disimpan.</p>{/if}
				<button
					type="submit"
					disabled={triage.isPending}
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
{/if}
