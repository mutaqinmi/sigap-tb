<script lang="ts">
	import { page } from '$app/state';
	import AssistantButton from '#lib/components/patient/AssistantButton.svelte';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	const assistant_available = $derived(
		['/app/pasien', '/app/pasien/jadwal', '/app/pasien/obat'].includes(page.url.pathname)
	);
</script>

{#if data.user.is_companion}
	<div class="mx-auto mb-3 flex max-w-md justify-center">
		<span class="rounded-full bg-primary-soft px-3 py-1 text-xs font-semibold text-primary">
			Pendamping
		</span>
	</div>
{/if}
{@render children()}

{#if assistant_available}
	<AssistantButton expand={page.url.pathname === '/app/pasien'} />
{/if}
