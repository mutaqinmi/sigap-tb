<script lang="ts">
	import type { Component } from 'svelte';
	import type { HTMLInputAttributes } from 'svelte/elements';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { Eye, EyeOff } from '@lucide/svelte';

	type Props = Omit<HTMLInputAttributes, 'value'> & {
		label: string;
		name: string;
		value?: string;
		error?: string[];
		icon?: Component<{ size?: number }>;
	};

	let {
		label,
		name,
		value = $bindable(''),
		error,
		icon: Icon,
		type = 'text',
		...rest
	}: Props = $props();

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
			bind:value
			aria-invalid={error ? 'true' : undefined}
			aria-describedby={error ? `${name}-error` : undefined}
			class={[
				'h-12 w-full rounded-field border bg-white text-sm font-medium',
				'placeholder:text-muted focus:ring-2 focus:outline-none',
				error
					? 'border-red-600 focus:ring-red-600/30'
					: 'border-primary focus:border-primary focus:ring-primary/30',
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
	{#if error}
		<p
			id="{name}-error"
			class="mt-1 text-xs font-medium text-red-700"
			transition:slide={{ duration: prefersReducedMotion.current ? 0 : 180 }}
		>
			{error[0]}
		</p>
	{/if}
</div>
