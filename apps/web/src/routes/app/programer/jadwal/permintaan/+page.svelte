<script lang="ts">
	import { ArrowRight } from '@lucide/svelte';
	import { enhance } from '$app/forms';
	import { resolve } from '$app/paths';
	import Button from '#lib/components/Button.svelte';
	import Dialog from '#lib/components/Dialog.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import type { PageProps } from './$types';

	type Request = PageProps['data']['requests'][number];

	const STATUS = {
		menunggu: { label: 'Menunggu', tone: 'bg-amber-50 text-amber-800' },
		disetujui: { label: 'Disetujui', tone: 'bg-primary-soft text-primary' },
		ditolak: { label: 'Ditolak', tone: 'bg-[#fdecea] text-[#b23b1b]' }
	};

	let { data }: PageProps = $props();

	let chosen = $state<{ request: Request; status: 'disetujui' | 'ditolak' }>();
	let sending = $state(false);

	const verb = $derived(chosen?.status === 'disetujui' ? 'Setujui' : 'Tolak');
	const date = (value: string) =>
		new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeZone: 'UTC' }).format(
			new Date(value)
		);
</script>

<svelte:head><title>Permintaan Jadwal · Sigap-TB</title></svelte:head>

<div class="mx-auto max-w-md md:max-w-xl">
	<PageHeader title="Permintaan Jadwal" back={resolve('/app/programer/jadwal')} />

	<ul class="mt-5 grid gap-3">
		{#each data.requests as item (item.id)}
			<li class="rounded-lg border border-[#eaeaea] bg-white p-3.5">
				<div class="flex items-start gap-3">
					<div class="min-w-0 flex-1">
						<p class="text-xs text-muted">ID {item.patientCode}</p>
						<p class="truncate font-semibold text-primary" title={item.name}>{item.name}</p>
					</div>
					<span
						class={[
							'shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold',
							STATUS[item.status].tone
						]}
					>
						{STATUS[item.status].label}
					</span>
				</div>
				<p class="mt-3 text-sm font-semibold">{item.visit}</p>
				<p class="flex flex-wrap items-center gap-x-2 text-sm">
					<span class="text-muted">{date(item.from)}</span>
					<ArrowRight size={14} aria-label="menjadi" />
					<span class="font-semibold">{date(item.to)}</span>
				</p>
				<p class="mt-2 text-sm break-words text-muted">{item.reason}</p>
				{#if item.status === 'menunggu'}
					<div class="mt-3 grid grid-cols-2 gap-3">
						<Button
							variant="outline"
							onclick={() => (chosen = { request: item, status: 'ditolak' })}
						>
							Tolak
						</Button>
						<Button onclick={() => (chosen = { request: item, status: 'disetujui' })}>
							Setujui
						</Button>
					</div>
				{/if}
			</li>
		{:else}
			<li class="text-center text-sm text-muted">Tidak ada permintaan.</li>
		{/each}
	</ul>
</div>

<Dialog open={Boolean(chosen)} label="Konfirmasi permintaan" onclose={() => (chosen = undefined)}>
	{#if chosen}
		<h2 class="text-lg font-bold">{verb} perubahan jadwal?</h2>
		<p class="mt-1 text-sm text-muted">
			Jawaban untuk <strong class="text-ink">{chosen.request.name}</strong> tidak bisa diubah.
		</p>
		<form
			method="POST"
			action="?/answer"
			use:enhance={() => {
				sending = true;
				return async ({ update }) => {
					await update();
					sending = false;
					chosen = undefined;
				};
			}}
		>
			<input type="hidden" name="id" value={chosen.request.id} />
			<input type="hidden" name="status" value={chosen.status} />
			<Button type="submit" class="mt-5" disabled={sending}>Ya, {verb}</Button>
		</form>
		<button
			type="button"
			onclick={() => (chosen = undefined)}
			class="mt-1 h-11 w-full cursor-pointer text-sm font-semibold text-muted"
		>
			Batal
		</button>
	{/if}
</Dialog>
