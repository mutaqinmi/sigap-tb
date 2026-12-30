<script lang="ts">
	import { Bell } from '@lucide/svelte';
	import { resolve } from '$app/paths';
	import avatar from '#lib/assets/patient/avatar.png';

	type Props = {
		name: string;
		facility: string;
		hasUnread?: boolean;
		notificationHref?: string;
	};

	let {
		name,
		facility,
		hasUnread = false,
		notificationHref = resolve('/app/programer/notifikasi')
	}: Props = $props();
</script>

<header class="flex items-center gap-3">
	<img src={avatar} alt="" class="size-11 shrink-0 rounded-full object-cover" />
	<div class="min-w-0 flex-1">
		<p class="truncate font-semibold" title={name}>{name}</p>
		<p class="truncate text-xs text-muted" title={facility}>{facility}</p>
	</div>
	<!-- eslint-disable svelte/no-navigation-without-resolve -- href is resolved by the caller or default -->
	<a
		href={notificationHref}
		class="relative flex size-11 shrink-0 items-center justify-center rounded-full bg-surface transition active:scale-90"
	>
		<Bell size={20} />
		{#if hasUnread}
			<span class="absolute top-2 right-2.5 size-2.5 rounded-full bg-[#ec5b35]"></span>
		{/if}
		<span class="sr-only">{hasUnread ? 'Ada notifikasi baru' : 'Notifikasi'}</span>
	</a>
	<!-- eslint-enable svelte/no-navigation-without-resolve -->
</header>
