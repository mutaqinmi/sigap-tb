<script lang="ts">
	import AppNav from '#lib/components/AppNav.svelte';
	import { NAVIGATION } from '#lib/navigation.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();
</script>

<div class="min-h-dvh pb-28 lg:pb-0 lg:pl-64">
	<main class="enter mx-auto w-full max-w-5xl px-5 py-6 lg:px-8">
		{@render children()}
	</main>
</div>

<AppNav items={NAVIGATION[data.user.role]} />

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