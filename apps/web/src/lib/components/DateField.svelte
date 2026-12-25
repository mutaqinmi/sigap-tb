<script lang="ts">
	import { Calendar, Clock } from '@lucide/svelte';

	type Props = {
		label: string;
		name: string;
		type: 'date' | 'time';
		value?: string;
		max?: string;
		placeholder: string;
	};

	let { label, name, type, value = $bindable(''), max, placeholder }: Props = $props();

	const text = $derived.by(() => {
		if (!value) return placeholder;
		if (type === 'time') return value.replace(':', ' : ');
		return new Intl.DateTimeFormat('id-ID', { dateStyle: 'long', timeZone: 'UTC' }).format(
			new Date(value)
		);
	});

	// Opens the native picker while the text keeps the designed format
	function openPicker(event: MouseEvent) {
		try {
			(event.currentTarget as HTMLInputElement).showPicker();
		} catch {
			// Older browsers still allow typing in the field
		}
	}
</script>

<label class="block">
	<span class="text-xs font-semibold text-muted uppercase">{label}</span>
	<span
		class="relative mt-1.5 flex h-12 items-center justify-between rounded-field border border-line px-3.5 text-sm focus-within:border-primary"
	>
		<span class={[!value && 'text-neutral-400']}>{text}</span>
		{#if type === 'date'}
			<Calendar size={20} class="text-neutral-400" />
		{:else}
			<Clock size={20} class="text-neutral-400" />
		{/if}
		<input
			{name}
			{type}
			{max}
			required
			bind:value
			onclick={openPicker}
			class="absolute inset-0 size-full cursor-pointer opacity-0"
		/>
	</span>
</label>
