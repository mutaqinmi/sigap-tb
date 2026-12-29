<script lang="ts">
	import { ArrowLeft } from '@lucide/svelte';

	// The address must already come from resolve()
	let { title, back }: { title: string; back: string } = $props();
</script>

<header class="relative flex min-h-11 items-center justify-center px-12">
	<!-- eslint-disable svelte/no-navigation-without-resolve -->
	<a
		href={back}
		aria-label="Kembali"
		class="absolute left-0 flex size-11 items-center justify-center text-primary"
	>
		<ArrowLeft size={22} />
	</a>
	<!-- eslint-enable svelte/no-navigation-without-resolve -->
	<h1 class="text-center text-xl font-semibold">{title}</h1>
</header>
