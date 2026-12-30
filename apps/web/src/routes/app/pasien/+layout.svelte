<script lang="ts">
	import { page } from '$app/state';
	import AssistantButton from '#lib/components/patient/AssistantButton.svelte';
	import type { LayoutProps } from './$types';

	let { children }: LayoutProps = $props();

	const assistant_available = $derived(
		['/app/pasien', '/app/pasien/jadwal', '/app/pasien/obat'].includes(page.url.pathname)
	);
</script>

{@render children()}

{#if assistant_available}
	<AssistantButton expand={page.url.pathname === '/app/pasien'} />
{/if}
