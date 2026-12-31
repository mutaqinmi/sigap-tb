<script lang="ts">
	import { resolve } from '$app/paths';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import Button from '#lib/components/Button.svelte';
	import type { PageProps } from './$types';
	import { createQuery } from '@tanstack/svelte-query';
	import QueryState from '#lib/components/QueryState.svelte';
	import { specimen } from '#lib/queries/checkSpecimen.ts';
	let { data: route, params }: PageProps = $props();
	const query = createQuery(() => specimen(route.user.id, params.code));
	const data = $derived(query.data!);
	import { useReceive } from '#lib/queries/mutations.ts';
	const receive = useReceive();
</script>

{#if query.isError || !query.data}<QueryState {query} />{:else}
	<div class="mx-auto max-w-md space-y-4">
		<PageHeader title="Spesimen" back={resolve('/app/laboran')} />
		<h2 class="text-xl font-semibold">{data.qr_code}</h2>
		<a
			class="block font-semibold text-primary underline"
			href={resolve('/app/laboran/sampel/[code]', { code: data.qr_code })}
		>
			Buka detail spesimen
		</a>
		<p>Status {data.status.replaceAll('_', ' ')}</p>

		{#if receive.isError}<p role="alert">
				Penerimaan gagal. Periksa status pengiriman spesimen.
			</p>{/if}{#if data.status === 'dikumpulkan' || data.status === 'dalam_perjalanan'}
			<form
				onsubmit={(event) => {
					event.preventDefault();
					receive.mutate(data.id);
				}}
			>
				<Button type="submit" disabled={receive.isPending}>Konfirmasi penerimaan spesimen</Button>
			</form>
		{/if}
	</div>
{/if}
