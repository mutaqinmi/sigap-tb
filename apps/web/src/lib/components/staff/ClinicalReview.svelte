<script lang="ts">
	import { api, type Schema } from '#lib/api.ts';
	import { useWrite } from '#lib/queries/mutations.ts';
	import Button from '#lib/components/Button.svelte';

	let { review, reload }: { review: Schema['ReviewRead']; reload: () => void } = $props();
	const report = $derived(review.assessment);
	const plan = $derived(report?.appointment);
	const options = $derived(plan ? [plan, ...(report?.alternatives ?? [])] : []);
	let selection = $state<string>();
	const selected = $derived(
		options.find((option) => option.session_id === (selection ?? plan?.session_id))
	);
	const date = new Intl.DateTimeFormat('id-ID', {
		dateStyle: 'long',
		timeStyle: 'short',
		timeZone: 'Asia/Jakarta'
	});
	function interval(start: string, end: string) {
		return date.formatRange(new Date(start), new Date(end)) + ' WIB';
	}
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
		if (!review.action_id || decision.isPending || (value === 'approve' && plan && !selected))
			return;
		decision.mutate({
			thread_id: review.thread_id,
			action_id: review.action_id,
			expected_version: review.version,
			decision: value,
			expected_session_id: value === 'approve' ? selected?.session_id : undefined
		});
	}
</script>

{#if review.status === 'approved' && plan && report?.executed_visit_id}
	<section role="status" class="mb-5 rounded-field bg-primary-soft p-4 text-sm text-primary">
		<h3 class="font-bold">{plan.visit_id ? 'Jadwal berhasil diubah' : 'Pemeriksaan terjadwal'}</h3>
		<p class="mt-1">{interval(plan.starts_at, plan.ends_at)}</p>
	</section>
{:else if review.status === 'pending' && review.action_id && (plan || report?.proposal === 'notify_health_worker')}
	<section class="mb-5 grid gap-3 rounded-field border border-line p-4 text-sm">
		{#if plan}
			<h3 class="font-semibold">
				{plan.visit_id ? 'Ubah jadwal kunjungan' : 'Jadwalkan pemeriksaan'}
			</h3>
			{#if plan.previous_start && plan.previous_end}
				<p>Jadwal semula · {interval(plan.previous_start, plan.previous_end)}</p>
			{:else if report?.existing_visit_ids?.length}
				<p class="text-amber-800">
					Pasien sudah memiliki jadwal. Pemeriksaan ini akan ditambahkan sebagai kunjungan baru.
				</p>
			{/if}
			<label class="grid gap-1.5">
				<span class="font-medium">Sesi poli yang tersedia</span>
				<select
					class="h-12 w-full min-w-0 rounded-field border border-line bg-white px-2 text-sm"
					disabled={decision.isPending}
					value={selection ?? plan.session_id}
					onchange={(event) => (selection = event.currentTarget.value)}
				>
					{#each options as option, index (option.session_id)}
						<option value={option.session_id}>
							{interval(option.starts_at, option.ends_at)}{index === 0 ? ' · Terawal' : ''}
						</option>
					{/each}
				</select>
			</label>
			{#if selected}
				<p class="font-semibold text-primary">{interval(selected.starts_at, selected.ends_at)}</p>
				<p class="text-xs text-muted">
					Konfirmasikan waktu dengan pasien sebelum menyimpan jadwal.
				</p>
			{:else}<p role="alert">Sesi berubah. Pilih sesi lain.</p>{/if}
		{:else}
			<p>
				Kirim permintaan tindak lanjut ke petugas fasilitas ini? Tindakan ini tidak membuat janji
				pemeriksaan.
			</p>
		{/if}
		<Button
			disabled={decision.isPending || (!!plan && !selected)}
			onclick={() => decide('approve')}
		>
			{decision.isPending
				? 'Menyimpan…'
				: plan
					? plan.visit_id
						? 'Ubah Jadwal'
						: 'Jadwalkan Pemeriksaan'
					: 'Kirim permintaan'}
		</Button>
		<Button variant="outline" disabled={decision.isPending} onclick={() => decide('reject')}>
			Tolak usulan
		</Button>
		{#if decision.isError}
			<p role="alert">Keputusan belum terkonfirmasi. Periksa kembali ketersediaan sesi.</p>
			<button class="min-h-11 font-semibold text-primary" onclick={reload}>Muat ulang</button>
		{/if}
	</section>
{:else if review.status === 'queued'}
	<p class="mb-4 text-center text-sm text-muted" role="status">
		Usulan tindak lanjut sedang disiapkan.
	</p>
{:else if report?.outcome === 'emergency'}
	<p role="alert" class="mb-4 text-sm font-semibold text-red-700">{report.summary}</p>
{:else if report?.question}
	<p class="mb-4 text-sm text-muted">{report.question}</p>
{/if}
