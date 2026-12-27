<script lang="ts">
	import { Calendar } from '@lucide/svelte';

	type Props = { title: string; date: string; done: boolean };

	let { title, date, done }: Props = $props();
</script>

<div class="flex min-h-17 items-center gap-3 rounded-field border border-[#e0e0e0] px-4 py-2.5">
	<span class="h-7 w-[3px] shrink-0 rounded-full bg-[#7cbfba]"></span>
	<div class="min-w-0 flex-1">
		<p class="text-sm font-semibold text-[#2f7791]">{title}</p>
		<p class="flex items-center gap-1 pt-1 text-xs text-neutral-500">
			<Calendar size={14} />
			{date}
		</p>
	</div>
	{#if done}
		<span class="rounded-full bg-[#2f7791] px-2.5 py-1 text-xs font-semibold text-white">
			Selesai
		</span>
	{/if}
</div>
