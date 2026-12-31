<script lang="ts">
	import { resolve } from '$app/paths';
	import { prefersReducedMotion } from 'svelte/motion';
	import { slide } from 'svelte/transition';
	import { superForm, type Infer, type SuperValidated } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import { isAxiosError } from 'axios';
	import { specimenCodeSchema } from '#lib/schemas/specimen.ts';
	import { useQueryClient } from '@tanstack/svelte-query';
	import type { Schema } from '#lib/api.ts';
	import { specimen } from '#lib/queries/checkSpecimen.ts';

	type Props = { userId: string; data: SuperValidated<Infer<typeof specimenCodeSchema>> };

	const client = useQueryClient();
	let { data, userId }: Props = $props();
	let result = $state<Schema['SpecimenRead'] | null>(null);
	let message = $state<string | null>(null);

	// superForm takes the initial value once and tracks the form itself
	// svelte-ignore state_referenced_locally
	const { form, errors, submitting, enhance } = superForm(data, {
		SPA: true,
		validators: zod4Client(specimenCodeSchema),
		async onUpdate({ form }) {
			if (!form.valid) return;

			result = null;
			message = null;
			try {
				result = await client.query(specimen(userId, form.data.code));
			} catch (error) {
				message = isAxiosError(error)
					? error.response?.status === 404
						? 'ID QR spesimen tidak ditemukan di laboratorium ini.'
						: 'Gagal mengambil data spesimen dari server.'
					: 'Terjadi kesalahan saat memeriksa spesimen.';
			}
		}
	});
</script>

<form method="POST" use:enhance class="mt-3">
	<div
		class={[
			'flex items-center rounded-full border-2 p-1 transition-colors',
			$errors.code ? 'border-red-600' : 'border-[#e8e8e8] focus-within:border-primary'
		]}
	>
		<input
			name="code"
			aria-label="ID QR Spesimen"
			aria-invalid={$errors.code ? 'true' : undefined}
			aria-describedby={$errors.code ? 'code-error' : undefined}
			placeholder="ID QR Spesimen"
			autocomplete="off"
			autocapitalize="characters"
			spellcheck="false"
			maxlength="12"
			bind:value={$form.code}
			class="h-9 min-w-0 flex-1 bg-transparent px-3 text-sm uppercase placeholder:normal-case focus:outline-none"
		/>
		<button
			type="submit"
			disabled={$submitting}
			class="h-9 shrink-0 cursor-pointer rounded-full bg-primary px-4 text-sm font-bold text-white transition hover:bg-primary-hover active:scale-95 disabled:opacity-60"
		>
			Cek ID
		</button>
	</div>
	{#if $errors.code}
		<p
			id="code-error"
			role="alert"
			transition:slide={{ duration: prefersReducedMotion.current ? 0 : 180 }}
			class="px-3 pt-2 text-sm text-red-700"
		>
			{$errors.code[0]}
		</p>
	{/if}
	{#if message}
		<p role="alert" class="px-3 pt-2 text-sm text-red-700">{message}</p>
	{/if}
	{#if result}
		<div role="status" class="mt-3 rounded-field border border-line p-3 text-sm">
			<a
				class="font-semibold underline"
				href={resolve('/app/laboran/pindai/[code]', { code: result.qr_code })}
			>
				{result.qr_code} · Lihat detail
			</a>
			<p class="mt-1">Status: {result.status}</p>
		</div>
	{/if}
</form>
