<script lang="ts">
	import { api, type Schema } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import Button from '#lib/components/Button.svelte';

	let {
		review,
		reload,
		checking = false
	}: { checking?: boolean; review: Schema['ReviewRead']; reload: () => void } = $props();
	const texts: Record<Schema['ReviewRead']['status'], string> = {
		queued: 'Usulan tindak lanjut sedang disiapkan.',
		pending: 'Usulan menunggu keputusan Anda.',
		complete: 'Tinjau keluhan dan tentukan tindak lanjut.',
		approved: 'Permintaan tindak lanjut sudah dikirim.',
		rejected: 'Usulan ditolak.',
		stale: 'Data telah berubah. Tinjau kembali keluhan.',
		expired: 'Usulan telah kedaluwarsa.',
		failed: 'Usulan tidak tersedia. Lanjutkan tinjauan manual.'
	};
	const decision = useWrite(
		async (body: Schema['ResumeRequest']) => api.post<Schema['Reply']>('/agent/resume', body),
		'complaints',
		'notifications',
		'dashboard',
		'calendar',
		'visits',
		'patients'
	);
	function decide(value: 'approve' | 'reject') {
		if (!review.action_id || decision.isPending) return;
		decision.mutate({
			thread_id: review.thread_id,
			action_id: review.action_id,
			expected_version: review.version,
			decision: value,
			expected_session_id: value === 'approve' ? plan?.session_id : undefined
		});
	}
	const checkTexts = {
		queued: 'Muat ulang untuk memeriksa jadwal kunjungan.',
		complete: 'Belum ada janji baru. Buka Lihat Jadwal untuk meninjau jadwal pasien.',
		rejected: 'Usulan ditolak. Gunakan Lihat Jadwal untuk mengatur kunjungan secara manual.',
		stale: 'Jadwal atau data pasien berubah. Periksa kembali melalui Lihat Jadwal.',
		expired: 'Usulan kedaluwarsa. Periksa kembali melalui Lihat Jadwal.'
	};
	const statusText = $derived(checking ? { ...texts, ...checkTexts } : texts);
	const report = $derived(review.assessment);
	const plan = $derived(report?.appointment);
	const date = new Intl.DateTimeFormat('id-ID', {
		dateStyle: 'long',
		timeStyle: 'short',
		timeZone: 'Asia/Jakarta'
	});
	function interval(start: string, end: string) {
		return date.formatRange(new Date(start), new Date(end)) + ' WIB';
	}
	const proposed = $derived(plan ? interval(plan.starts_at, plan.ends_at) : '');
	const previous = $derived(
		plan?.previous_start && plan.previous_end
			? interval(plan.previous_start, plan.previous_end)
			: ''
	);
</script>

<section class="mb-6 grid gap-3 rounded-field border border-line p-4 text-sm">
	<h3 class="font-semibold">Tinjauan keluhan</h3>
	<p role="status">
		{review.status === 'approved' && plan
			? 'Jadwal yang disetujui — ' + proposed
			: statusText[review.status]}
	</p>
	{#if report && !['expired', 'stale'].includes(review.status)}
		{#if !report.intake || review.status !== 'queued'}<p>{report.summary}</p>{/if}
		{#if report.question}<p>Pertanyaan klarifikasi untuk pasien — {report.question}</p>{/if}
		{#if report.evidence?.length}
			<details>
				<summary class="cursor-pointer font-medium text-primary">Referensi untuk diperiksa</summary>
				<ul class="mt-2 list-disc pl-4">
					{#each report.evidence as ref (ref.chunk_id)}<li>{ref.citation}</li>{/each}
				</ul>
			</details>
		{/if}
	{/if}
	{#if review.status === 'pending' && review.action_id && (report?.proposal === 'notify_health_worker' || plan)}
		<p>
			{#if plan}
				{#if previous}
					Pindahkan kunjungan {plan.kind === 'pickup' ? 'pengambilan obat' : 'tindak lanjut'} dari {previous}
					ke {proposed}?
				{:else}
					Jadwalkan kunjungan tindak lanjut pada {proposed}?
				{/if}
			{:else}
				Kirim permintaan tindak lanjut ke kotak masuk petugas di fasilitas ini? Keputusan dan jadwal
				tetap terpisah.
			{/if}
		</p>
		<div class="grid grid-cols-2 gap-2">
			<Button variant="outline" disabled={decision.isPending} onclick={() => decide('reject')}>
				Tolak usulan
			</Button>
			<Button disabled={decision.isPending} onclick={() => decide('approve')}>
				{plan ? (previous ? 'Ubah jadwal' : 'Jadwalkan') : 'Kirim permintaan'}
			</Button>
		</div>
	{/if}
	{#if decision.isError}<p role="alert">
			Keputusan belum terkonfirmasi. Muat ulang untuk memeriksa status terbaru.
		</p>{/if}
	{#if review.status === 'queued' || decision.isError}<button
			class="min-h-11 font-semibold text-primary"
			onclick={reload}
		>
			Muat ulang
		</button>{/if}
</section>
