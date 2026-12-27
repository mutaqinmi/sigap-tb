<script lang="ts">
	import { Calendar, Clock } from '@lucide/svelte';

	import FieldError from '#lib/components/FieldError.svelte';

	type Props = {
		label: string;
		name: string;
		type: 'date' | 'time';
		value?: string;
		max?: string;
		placeholder: string;
		error?: string[];
	};

	let { label, name, type, value = $bindable(''), max, placeholder, error }: Props = $props();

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
		class={[
			'relative mt-1.5 flex h-12 items-center justify-between rounded-field border px-3.5 text-sm',
			error ? 'border-red-600' : 'border-line focus-within:border-primary'
		]}
		data-invalid={error ? '' : undefined}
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
			bind:value
			onclick={openPicker}
			class="absolute inset-0 size-full cursor-pointer opacity-0"
		/>
	</span>
	<FieldError errors={error} />
</label>
