<script lang="ts">
	import { page } from '$app/state';
	import AppNav from '#lib/components/AppNav.svelte';
	import AssistantButton from '#lib/components/patient/AssistantButton.svelte';
	import { NAVIGATION } from '#lib/navigation.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	// Screens below the sample list and the camera have no bottom bar in the design;
	// the desktop sidebar stays
	const focused = $derived(
		page.route.id?.startsWith('/(app)/sampel/') ||
			page.route.id?.startsWith('/(app)/pasien/') ||
			page.route.id?.startsWith('/(app)/jadwal/') ||
			page.route.id?.startsWith('/(app)/keluhan/') ||
			page.route.id?.startsWith('/(app)/kelola-akses') ||
			page.route.id === '/(app)/pindai' ||
			page.route.id === '/(app)/data-kesehatan' ||
			page.route.id === '/(app)/notifikasi' ||
			page.route.id === '/(app)/asisten'
	);

	// The patient reaches the assistant from a floating button instead of the menu
	const assistant = $derived(
		data.user.role === 'pasien' && ['/beranda', '/jadwal', '/obat'].includes(page.url.pathname)
	);
</script>

<div class={['min-h-dvh lg:pb-0 lg:pl-64', !focused && 'pb-28']}>
	<main class="enter mx-auto w-full max-w-5xl px-5 py-6 lg:px-8">
		{@render children()}
	</main>
</div>

{#if assistant}
	<AssistantButton expand={page.url.pathname === '/beranda'} />
{/if}

<div class={[focused && 'max-lg:hidden']}>
	<AppNav items={NAVIGATION[data.user.role]} />
</div>

<style>
	/* Plays once when the app shell mounts: first load, reload, or after login */
	@media (prefers-reduced-motion: no-preference) {
		.enter {
			animation: enter 0.35s ease-out backwards;
		}
	}

	@keyframes enter {
		from {
			opacity: 0;
			transform: translateY(12px);
		}
	}
</style>
