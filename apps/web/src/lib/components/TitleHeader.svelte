<script lang="ts">
	import { Bell } from '@lucide/svelte';
	import { resolve } from '$app/paths';

	let { title, hasUnread = false }: { title: string; hasUnread?: boolean } = $props();
</script>

<header class="flex items-center justify-between gap-3">
	<h1 class="min-w-0 truncate text-xl font-semibold">{title}</h1>
	<a
		href={resolve('/app/laboran/notifikasi')}
		class="relative flex size-11 shrink-0 items-center justify-center rounded-full bg-surface transition active:scale-90"
	>
		<Bell size={20} />
		{#if hasUnread}
			<span class="absolute top-2 right-2.5 size-2.5 rounded-full bg-[#ec5b35]"></span>
		{/if}
		<span class="sr-only">{hasUnread ? 'Ada notifikasi baru' : 'Notifikasi'}</span>
	</a>
</header>
