<script lang="ts">
	import type { Component } from 'svelte';
	import type { HTMLInputAttributes } from 'svelte/elements';
	import { Eye, EyeOff } from '@lucide/svelte';

	type Props = HTMLInputAttributes & {
		label: string;
		name: string;
		icon?: Component<{ size?: number }>;
	};

	let { label, name, icon: Icon, type = 'text', ...rest }: Props = $props();

	let revealed = $state(false);
	const isPassword = $derived(type === 'password');
</script>

<div>
	<label for={name} class="mb-1.5 block text-sm font-semibold">{label}</label>
	<div class="relative">
		{#if Icon}
			<span class="pointer-events-none absolute inset-y-0 left-3.5 flex items-center text-muted">
				<Icon size={18} />
			</span>
		{/if}
		<input
			id={name}
			{name}
			type={isPassword && revealed ? 'text' : type}
			class={[
				'h-12 w-full rounded-field border border-primary bg-white text-sm font-medium',
				'placeholder:text-muted focus:border-primary focus:ring-2 focus:ring-primary/30 focus:outline-none',
				Icon ? 'pl-10' : 'pl-3.5',
				isPassword ? 'pr-12' : 'pr-3.5'
			]}
			{...rest}
		/>
		{#if isPassword}
			<button
				type="button"
				class="absolute inset-y-0 right-1 flex w-11 cursor-pointer items-center justify-center text-muted"
				aria-label={revealed ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'}
				onclick={() => (revealed = !revealed)}
			>
				{#if revealed}<EyeOff size={18} />{:else}<Eye size={18} />{/if}
			</button>
		{/if}
	</div>
</div>