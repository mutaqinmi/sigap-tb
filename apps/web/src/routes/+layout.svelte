<script lang="ts">
	import './layout.css';
	import { onMount } from 'svelte';
	import { observeSession } from '#lib/queries/session.ts';
	import { onNavigate } from '$app/navigation';
	import favicon from '#lib/assets/favicon.svg';
	import type { LayoutProps } from './$types';
	import { QueryClientProvider } from '@tanstack/svelte-query';

	let { data, children }: LayoutProps = $props();

	onMount(() => observeSession(data.queryClient));

	// Cross-fade between pages where the browser supports view transitions
	onNavigate((navigation) => {
		// Switching a tab only changes the query, so the whole page should not fade
		const tabSwitch =
			navigation.type === 'link' && navigation.from?.url.pathname === navigation.to?.url.pathname;
		if (!document.startViewTransition || tabSwitch) return;
		return new Promise((resolve) => {
			document.startViewTransition(async () => {
				resolve();
				await navigation.complete;
			});
		});
	});
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<QueryClientProvider client={data.queryClient}>
	{@render children()}
</QueryClientProvider>
