<script lang="ts">
	import { ChevronRight, FileText, Plus } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import VisitCard from '#lib/components/patient/VisitCard.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import PatientData from '#lib/components/staff/PatientData.svelte';
	import Tabs from '#lib/components/staff/Tabs.svelte';
	import type { PageProps } from './$types';

	const TABS = [
		{ value: 'pasien', label: 'Pasien' },
		{ value: 'obat', label: 'Obat' },
		{ value: 'jadwal', label: 'Jadwal' }
	];
	const TINTS = [
		'bg-primary-soft text-primary',
		'bg-[#e8eefe] text-[#668efb]',
		'bg-[#fdeee9] text-[#ec7a52]',
		'bg-[#fdf4e3] text-[#efae45]'
	];

	let { data }: PageProps = $props();

	let tab = $state(page.url.searchParams.get('tab') === 'obat' ? 'obat' : 'pasien');
	let confirming = $state(false);
	let pending = $state(false);

	const patient = $derived(data.patient);
	const indicated = $derived(patient.stage === 'terindikasi');
	const fresh = $derived(!indicated && page.url.searchParams.has('baru'));
	const items = $derived([
		{ label: 'ID Pasien', value: `ID ${patient.code}` },
		{ label: 'NIK', value: patient.nik },
		{ label: 'Nama Lengkap', value: patient.name },
		{
			label: 'Tanggal Lahir',
			value: new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
				new Date(patient.birthDate)
			)
		},
		{ label: 'Jenis Kelamin', value: patient.sex },
		{ label: 'Usia', value: `${patient.age} tahun` },
		{ label: 'No HP', value: patient.phone ?? '-' },
		{ label: 'Status Lab', value: patient.hasResult ? 'Hasil sudah keluar' : 'Hasil belum keluar' },
		{ label: 'Email', value: patient.email ?? '-', wide: true }
	]);
	const list = $derived(
		`${resolve('/app/programer/pasien')}${indicated ? '?tab=terindikasi' : ''}`
	);
</script>

<svelte:head><title>{fresh ? 'Pasien Baru' : 'Detail Pasien'} · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<PageHeader title={fresh ? 'Pasien Baru' : 'Detail Pasien'} back={list} />

	{#if indicated}
		<div class="mt-4">
			<Tabs label="Bagian detail pasien" tabs={TABS} bind:value={tab} />
		</div>
	{/if}

	{#key tab}
		<div class="panel mt-4 grid gap-4 pb-6">
			{#if tab === 'pasien'}
				<PatientData {items} />

				{#if indicated}
					<ul class="grid gap-3">
						{#each data.examinations as exam, index (exam.key)}
							<li>
								<svelte:element
									this={exam.available ? 'a' : 'div'}
									href={exam.available
										? resolve('/app/programer/pasien/[code]/hasil/[period]', {
												code: patient.code,
												period: exam.key
											})
										: undefined}
									class={[
										'flex min-h-14 items-center gap-3 rounded-field px-3 py-2 shadow-card',
										exam.available ? 'transition active:scale-[0.99]' : 'opacity-55'
									]}
								>
									<span
										class={[
											'flex size-9 shrink-0 items-center justify-center rounded-lg',
											TINTS[index % TINTS.length]
										]}
									>
										<FileText size={18} />
									</span>
									<span class="min-w-0 flex-1">
										<span class="block text-sm font-semibold">{exam.title}</span>
										{#if !exam.available}
											<span class="block text-xs text-muted">Belum ada hasil</span>
										{/if}
									</span>
									{#if exam.available}<ChevronRight size={18} class="shrink-0" />{/if}
								</svelte:element>
							</li>
						{/each}
					</ul>
				{/if}
			{:else if tab === 'obat'}
				<Panel title="Obat yang Diberikan">
					<ul class="divide-y divide-[#eeeeee]">
						{#each data.medications as item (item.name)}
							<li class="flex items-start gap-3 py-2.5 first:pt-1 last:pb-1">
								<div class="min-w-0 flex-1">
									<p class="text-sm font-semibold">{item.name}</p>
									<p class="text-sm text-muted">{item.time}</p>
								</div>
								<span
									class="shrink-0 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-medium text-primary"
								>
									{item.dose}
								</span>
							</li>
						{:else}
							<li class="py-2 text-center text-sm text-muted">Belum ada obat.</li>
						{/each}
					</ul>
				</Panel>
				<a
					href={resolve('/app/programer/pasien/[code]/obat', { code: patient.code })}
					class="flex h-12 items-center justify-center gap-2 rounded-full border border-primary text-sm font-bold text-primary transition active:scale-95"
				>
					<Plus size={18} /> Tambah Obat
				</a>
			{:else}
				<Panel title="Jadwal Pasien">
					<ul class="grid gap-3">
						{#each data.visits as visit (visit.title)}
							<li><VisitCard {...visit} /></li>
						{:else}
							<li class="py-2 text-center text-sm text-muted">Belum ada jadwal.</li>
						{/each}
					</ul>
				</Panel>
			{/if}
		</div>
	{/key}

	{#if !indicated}
		<BottomBar>
			<Button onclick={() => (confirming = true)}>Tandai Terindikasi</Button>
		</BottomBar>
	{/if}
</div>

<Dialog open={confirming} label="Tandai terindikasi?" onclose={() => (confirming = false)}>
	<h2 class="text-lg font-bold">Tandai terindikasi?</h2>
	<p class="mt-1 text-sm text-muted">
		<strong class="break-words text-ink">{patient.name}</strong> akan dipindahkan ke daftar pasien terindikasi.
		Tindakan ini tidak bisa dibatalkan.
	</p>
	{#if !patient.hasResult}
		<p class="mt-2 text-sm font-semibold text-amber-700">Hasil lab pasien ini belum keluar.</p>
	{/if}
	<form
		method="POST"
		action="?/indicate"
		use:enhance={() => {
			pending = true;
			return async ({ update }) => {
				await update();
				pending = false;
				confirming = false;
			};
		}}
	>
		<Button type="submit" class="mt-5" disabled={pending}>Tandai Terindikasi</Button>
	</form>
	<button
		type="button"
		onclick={() => (confirming = false)}
		class="mt-2 h-11 w-full cursor-pointer text-sm font-semibold text-muted"
	>
		Batal
	</button>
</Dialog>

<style>
	@media (prefers-reduced-motion: no-preference) {
		.panel {
			animation: rise 0.3s ease-out backwards;
		}
	}
</style>
