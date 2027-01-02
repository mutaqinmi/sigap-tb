<script lang="ts">
	import { Sparkles } from '@lucide/svelte';
	import ClinicalReview from '#lib/components/staff/ClinicalReview.svelte';
	import { useComplaintDecision } from '#lib/queries/mutations.ts';
	import { resolve } from '$app/paths';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { complaintStatus } from '#lib/complaints.ts';
	import type { PageProps } from './$types';

	const CHOICES = {
		periksa: { label: 'Perlu periksa', tone: 'bg-primary' },
		darurat: { label: 'Gawat darurat', tone: 'bg-[#c2451f] hover:bg-[#a93a18]' }
	};

	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { complaint as detailQuery } from '#lib/queries/complaint.ts';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => detailQuery(route.user, params));
	const data = $derived(query.data!);

	let chosen = $state<keyof typeof CHOICES>();
	const decision = useComplaintDecision();

	const complaint = $derived(data.complaint);
	const status = $derived(complaintStatus(complaint));
	const pendingVisit = $derived(
		data.review?.status === 'pending' && !!data.review.assessment?.appointment
	);
	const booked = $derived(
		data.review?.status === 'approved' && !!data.review.assessment?.executed_visit_id
	);
	const checking = $derived(complaint.decision === 'periksa');
	const missingSources = {
		empty: 'Belum ada pedoman yang diimpor.',
		inactive: 'Belum ada pedoman aktif dengan teks yang dapat ditelusuri.',
		no_match: 'Tidak ditemukan rujukan yang cocok dalam pedoman aktif.',
		unavailable: 'Pencarian pedoman sedang tidak tersedia.'
	};
	const retryText = {
		complete: 'Belum ada sesi yang sesuai.',
		expired: 'Usulan sudah kedaluwarsa.',
		stale: 'Jadwal atau data pasien berubah.',
		rejected: 'Usulan ditolak.',
		failed: 'Jadwal belum dapat diperiksa.',
		queued: 'Pemeriksaan jadwal belum selesai.',
		approved: 'Belum ada janji pemeriksaan.',
		pending: 'Tinjau usulan terlebih dahulu.'
	};
	function retry() {
		decision.mutate({ id: params.id, action: 'periksa' }, { onError: () => void query.refetch() });
	}
</script>

<svelte:head><title>Detail Keluhan · Sigap-TB</title></svelte:head>
{#if query.isError || !query.data}<QueryState {query} />{:else}
	{@const references = data.related.length
		? data.related
		: (data.review?.assessment?.evidence ?? [])}
	<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
		<PageHeader title="Detail Keluhan" back={resolve('/app/programer/keluhan')} />

		<div class="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1">
			<h2 class="text-xl font-semibold text-primary">
				ID {complaint.patientCode ?? complaint.patientId}
			</h2>
			<span class={['rounded-full px-2.5 py-0.5 text-xs font-semibold', status.tone]}>
				{booked ? 'Terjadwal' : status.label}
			</span>
			{#if complaint.byCompanion}<span
					class="rounded-full bg-surface px-2.5 py-0.5 text-xs font-semibold"
				>
					Pendamping
				</span>{/if}
		</div>
		<a
			href={resolve('/app/programer/pasien/[code]', { code: complaint.patientId })}
			class="flex min-h-11 w-fit items-center text-sm text-muted underline underline-offset-2"
		>
			{complaint.name}
		</a>
		<section class="mb-6 rounded-lg border border-[#eaeaea] bg-[#f6f6f6] p-0.75">
			<div class="flex flex-wrap items-center justify-between gap-2 px-2.5 py-1.5">
				<h3 class="text-sm font-semibold">Ringkasan Keluhan</h3>
				{#if complaint.intake?.generated}<span
						class="flex items-center gap-1 rounded-full bg-[#eaeefc] px-2.5 py-0.5 text-xs font-semibold text-[#2e47b5]"
					>
						<Sparkles size={14} /> Disusun agent
					</span>{/if}
			</div>
			<div class="rounded-[5px] border border-[#eaeaea] bg-white p-2.5 text-sm leading-6">
				<p class="whitespace-pre-line">{complaint.intake?.summary ?? complaint.detail}</p>
				{#if complaint.intake?.generated}
					<details class="mt-3">
						<summary class="cursor-pointer text-primary">
							Pesan asli {complaint.byCompanion ? 'pendamping' : 'pasien'}
						</summary>
						<p class="whitespace-pre-line">{complaint.detail}</p>
					</details>
				{/if}
				{#each complaint.intake?.evidence ?? [] as ref (ref.chunk_id)}
					<details class="mt-4">
						<summary class="cursor-pointer text-[#2e47b5]">
							Sumber: {ref.citation} · {ref.version}
						</summary>
						<blockquote class="mt-2 border-l-2 border-primary pl-3">{ref.quote}</blockquote>
					</details>
				{/each}

				{#if references.length}
					<details class="mt-4">
						<summary class="cursor-pointer text-[#2e47b5]">
							Pedoman terkait untuk ditinjau ({references.length})
						</summary>
						<ul class="mt-2 list-disc pl-4">
							{#each references as ref (ref.chunk_id)}
								<li>{ref.citation} · {ref.version}</li>
							{/each}
						</ul>
					</details>
				{:else if data.guidelineStatus && data.guidelineStatus !== 'available'}
					<p class="mt-4 text-xs text-muted">{missingSources[data.guidelineStatus]}</p>
				{/if}
			</div>
		</section>

		{#if data.review && complaint.decision !== 'darurat'}
			{#key data.review.thread_id + ':' + data.review.version}
				<ClinicalReview review={data.review} reload={() => void query.refetch()} />
			{/key}
		{/if}
		<BottomBar>
			<div class="grid w-full gap-3">
				{#if booked}
					{#if data.stage === 'terindikasi'}
						<!-- eslint-disable svelte/no-navigation-without-resolve -- append the tab to the resolved patient URL -->
						<a
							href={resolve('/app/programer/pasien/[code]', { code: complaint.patientId }) +
								'?tab=jadwal'}
							class="flex min-h-12 items-center justify-center rounded-full bg-primary text-sm font-bold text-white"
						>
							Lihat Jadwal Pasien
						</a>
						<!-- eslint-enable svelte/no-navigation-without-resolve -->
					{:else}<p role="status" class="text-center text-sm">
							Kunjungan tersimpan di jadwal pasien.
						</p>{/if}
				{:else if checking && !pendingVisit}
					<p role="status" class="text-center text-sm">
						{data.review ? retryText[data.review.status] : 'Jadwal belum tersedia.'} Belum ada janji baru.
					</p>
					{#if decision.isError}<p role="alert">
							Jadwal gagal diperiksa. Muat ulang halaman dan coba lagi.
						</p>{/if}
					<Button disabled={decision.isPending} onclick={retry}>
						{decision.isPending ? 'Memeriksa…' : 'Periksa Kembali Jadwal'}
					</Button>
					<!-- eslint-disable svelte/no-navigation-without-resolve -- append the complaint ID to the resolved route -->
					<a
						href={resolve('/app/programer/jadwal/baru') + '?keluhan=' + params.id}
						class="py-2 text-center text-sm font-semibold text-primary"
					>
						Tambah Sesi Poli
					</a>
					<!-- eslint-enable svelte/no-navigation-without-resolve -->
				{:else if complaint.decision}
					<p role="status" class="text-center text-sm font-semibold">
						{pendingVisit ? 'Menunggu persetujuan jadwal' : 'Keputusan tersimpan · ' + status.label}
					</p>
				{:else}
					{#if !pendingVisit}
						<p class="text-center text-xs font-semibold">Pilih tindak lanjut untuk pasien.</p>
						<Button variant="outline" onclick={() => (chosen = 'periksa')}>Perlu periksa</Button>
					{/if}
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
				{#if chosen === 'periksa'}
					Simpan keputusan untuk {complaint.name} dan periksa jadwal yang tersedia? Pemesanan memerlukan
					persetujuan Anda.
				{:else}
					Tindak lanjut untuk {complaint.name} tidak bisa diubah setelah disimpan.
				{/if}
			</p>
			<form
				onsubmit={(event) => {
					event.preventDefault();
					if (chosen)
						decision.mutate(
							{ id: params.id, action: chosen },
							{ onSuccess: () => (chosen = undefined) }
						);
				}}
			>
				{#if decision.isError}<p role="alert">Tindak lanjut gagal disimpan.</p>{/if}
				<button
					type="submit"
					disabled={decision.isPending}
					class={[
						'mt-5 h-12 w-full cursor-pointer rounded-full text-sm font-bold text-white disabled:opacity-60',
						CHOICES[chosen].tone
					]}
				>
					{decision.isPending && chosen === 'periksa' ? 'Memeriksa jadwal…' : 'Ya, Simpan'}
				</button>
			</form>
			<Button variant="outline" class="mt-3 border-2" onclick={() => (chosen = undefined)}>
				Batal
			</Button>
		{/if}
	</Dialog>
{/if}
