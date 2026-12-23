<script lang="ts">
	import AppNav from '#lib/components/AppNav.svelte';
	import { NAVIGATION } from '#lib/navigation.ts';
	import type { LayoutProps } from './$types';

	let { data, children }: LayoutProps = $props();
</script>

<div class="min-h-dvh pb-28 lg:pb-0 lg:pl-64">
	<main class="mx-auto w-full max-w-5xl px-5 py-6 lg:px-8">
		{@render children()}
	</main>
</div>

<AppNav items={NAVIGATION[data.user.role]} />