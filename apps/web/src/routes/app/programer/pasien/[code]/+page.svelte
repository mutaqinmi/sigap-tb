<script lang="ts">
	import { ChevronRight, FileText } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import { page } from '$app/state';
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

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { patient as detailQuery } from '#lib/queries/patient.ts';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => detailQuery(route.user, params));
	const data = $derived(query.data!);

	let tab = $state(page.url.searchParams.get('tab') === 'obat' ? 'obat' : 'pasien');

	const patient = $derived(data.patient);
	const fresh = $derived(page.url.searchParams.has('baru'));
	const items = $derived([
		{ label: 'ID Pasien', value: `ID ${patient.code}` },
		{ label: 'NIK', value: patient.nik },
		{ label: 'Nama Lengkap', value: patient.name },
		{
			label: 'Tanggal Lahir',
			value: patient.birthDate
				? new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
						new Date(patient.birthDate)
					)
				: '—'
		},
		{ label: 'Jenis Kelamin', value: patient.sex },
		{ label: 'No HP', value: patient.phone ?? '-' },
		{ label: 'Status Lab', value: patient.hasResult ? 'Hasil sudah keluar' : 'Hasil belum keluar' },
		{ label: 'Email', value: patient.email ?? '-', wide: true }
	]);
	const list = resolve('/app/programer/pasien');
</script>

<svelte:head><title>{fresh ? 'Pasien Baru' : 'Detail Pasien'} · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
		<PageHeader title={fresh ? 'Pasien Baru' : 'Detail Pasien'} back={list} />

		<div class="mt-4">
			<Tabs label="Bagian detail pasien" tabs={TABS} bind:value={tab} />
		</div>

		{#key tab}
			<div class="panel mt-4 grid gap-4 pb-6">
				{#if tab === 'pasien'}
					<PatientData {items} />

					{#if data.examinations.length}
						<ul class="grid gap-3">
							{#each data.examinations as exam, index (exam.key)}
								<li>
									<svelte:element
										this={exam.available ? 'a' : 'div'}
										href={exam.available
											? resolve('/app/programer/pasien/[code]/hasil/[period]', {
													code: patient.id,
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
							{#each data.medications as item (item.id)}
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
				{:else}
					<Panel title="Jadwal Pasien">
						<ul class="grid gap-3">
							{#each data.visits as visit (visit.id)}
								<li><VisitCard {...visit} /></li>
							{:else}
								<li class="py-2 text-center text-sm text-muted">Belum ada jadwal.</li>
							{/each}
						</ul>
					</Panel>
				{/if}
			</div>
		{/key}
	</div>
{/if}

<style>
	@media (prefers-reduced-motion: no-preference) {
		.panel {
			animation: rise 0.3s ease-out backwards;
		}
	}
</style>
