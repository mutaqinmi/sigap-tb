<script lang="ts">
	import { CircleCheck, CloudUpload, FileText, X } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { scale } from 'svelte/transition';
	import { RESULT_FILE } from '#lib/specimens.ts';

	type Props = { name: string; file: File | null };

	let { name, file = $bindable() }: Props = $props();

	let input: HTMLInputElement;
	let dragging = $state(false);
	let message = $state('');

	const duration = $derived(prefersReducedMotion.current ? 0 : 200);
	const size = $derived(file ? `${Math.max(1, Math.round(file.size / 1024))} KB` : '');

	// Clearing the state from the parent also empties the real input
	$effect(() => {
		if (!file) input.value = '';
	});

	function pick(files: FileList | null | undefined) {
		const next = files?.[0];
		if (!next) return;
		if (!RESULT_FILE.types.includes(next.type) || next.size > RESULT_FILE.maxMb * 1024 * 1024) {
			message = `Gunakan PDF, PNG, atau JPG maksimal ${RESULT_FILE.maxMb} MB.`;
			input.value = '';
			file = null;
			return;
		}
		message = '';
		file = next;
	}

	function drop(event: DragEvent) {
		event.preventDefault();
		dragging = false;
		const files = event.dataTransfer?.files;
		if (!files?.length) return;
		input.files = files;
		pick(files);
	}
</script>

<div>
	<span class="text-xs font-semibold text-neutral-500 uppercase">Hasil alat</span>
	<input
		bind:this={input}
		type="file"
		{name}
		accept={RESULT_FILE.types.join(',')}
		class="hidden"
		onchange={() => pick(input.files)}
	/>

	{#if file}
		<div
			in:scale={{ duration, start: 0.95 }}
			class="relative mt-1.5 flex items-center gap-3 rounded-[10px] border-2 border-[#e8e8e8] p-4"
		>
			<FileText size={32} class="shrink-0 text-red-500" />
			<div class="min-w-0 pr-8">
				<p class="truncate text-xs font-semibold">{file.name}</p>
				<p class="flex flex-wrap items-center gap-x-2 text-xs text-neutral-400">
					{size} dari {size}
					<span class="flex items-center gap-1 font-semibold text-neutral-500">
						<CircleCheck size={14} class="text-emerald-600" /> Selesai
					</span>
				</p>
			</div>
			<button
				type="button"
				aria-label="Hapus file"
				onclick={() => (file = null)}
				class="absolute top-0 right-0 flex size-11 cursor-pointer items-center justify-center text-neutral-400"
			>
				<X size={16} />
			</button>
		</div>
	{:else}
		<div
			role="group"
			aria-label="Unggah hasil alat"
			ondragover={(event) => {
				event.preventDefault();
				dragging = true;
			}}
			ondragleave={() => (dragging = false)}
			ondrop={drop}
			class={[
				'mt-1.5 flex flex-col items-center rounded-[10px] border-2 border-dashed px-4 py-5 text-center transition-colors',
				dragging ? 'border-primary bg-primary-soft' : 'border-[#e8e8e8]'
			]}
		>
			<CloudUpload size={26} class="text-primary" />
			<p class="mt-2 text-sm font-semibold text-primary">Unggah file</p>
			<p class="text-xs text-neutral-500">Unggah file hasil alat pemeriksaan ke sini.</p>
			<button
				type="button"
				onclick={() => input.click()}
				class="mt-4 min-h-9 cursor-pointer rounded-lg border border-[#e8e8e8] px-3.5 text-xs font-semibold text-neutral-500 transition hover:border-primary hover:text-primary active:scale-95"
			>
				Upload
			</button>
		</div>
	{/if}

	{#if message}<p role="alert" class="mt-1 text-xs text-red-700">{message}</p>{/if}
</div>