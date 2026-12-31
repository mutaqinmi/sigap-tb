<script lang="ts">
	import { page } from '$app/state';
	import AppNav from '#lib/components/AppNav.svelte';
	import { NAVIGATION } from '#lib/navigation.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();

	const focused_programer = $derived(
		page.route.id?.startsWith('/app/programer/pasien/') ||
			page.route.id?.startsWith('/app/programer/keluhan/') ||
			page.route.id?.startsWith('/app/programer/notifikasi')
	);

	const focused_laboran = $derived(
		page.route.id?.startsWith('/app/laboran/pindai') ||
			page.route.id?.startsWith('/app/laboran/sampel/')
	);

	const focused = $derived(focused_programer || focused_laboran);
</script>

<svelte:head><title>Sigap-TB</title></svelte:head>

<div class={['min-h-dvh lg:pb-0 lg:pl-64', !focused && 'pb-28']}>
	<main class="enter mx-auto w-full max-w-5xl px-5 py-6 lg:px-8">
		{#if /^\/app\/(laboran\/(sampel|riwayat)|programer\/(jadwal\/permintaan|kelola-akses|pasien\/[^/]+\/obat))(\/|$)/.test(page.url.pathname)}
			<p role="status" class="my-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
				Simulasi dengan data contoh. Jangan masukkan data pasien asli.
			</p>
		{/if}
		{@render children()}
	</main>
</div>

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
