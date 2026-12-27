<script lang="ts">
	import { CircleCheck, CloudUpload, X } from '@lucide/svelte';
	import { prefersReducedMotion } from 'svelte/motion';
	import { scale } from 'svelte/transition';
	import pdfIcon from '#lib/assets/icon-pdf.png';
	import FieldError from '#lib/components/FieldError.svelte';
	import { RESULT_FILE } from '#lib/specimens.ts';

	type Props = { name: string; file: File | null; error?: string[] };

	let { name, file = $bindable(), error }: Props = $props();

	let input: HTMLInputElement;
	let dragging = $state(false);
	let message = $state('');

	const duration = $derived(prefersReducedMotion.current ? 0 : 200);
	const size = $derived(file ? `${Math.max(1, Math.round(file.size / 1024))} KB` : '');

	// Keeps the real input, which is what gets sent, equal to the state. The parent can clear
	// the file, or restore it from a draft.
	$effect(() => {
		if (!file) input.value = '';
		else if (input.files?.[0] !== file) {
			const transfer = new DataTransfer();
			transfer.items.add(file);
			input.files = transfer.files;
		}
	});

	function pick(files: FileList | null | undefined) {
		const next = files?.[0];
		if (!next) return;
		if (!RESULT_FILE.types.includes(next.type) || next.size > RESULT_FILE.maxMb * 1024 * 1024) {
			message = `Gunakan file PDF maksimal ${RESULT_FILE.maxMb} MB.`;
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

<div class="min-w-0" data-invalid={error ? '' : undefined}>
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
			<img src={pdfIcon} alt="" width="40" height="40" class="size-10 shrink-0" />
			<div class="min-w-0 flex-1 pr-8">
				<p class="truncate text-xs font-semibold" title={file.name}>{file.name}</p>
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
				dragging ? 'border-primary bg-primary-soft' : error ? 'border-red-600' : 'border-[#e8e8e8]'
			]}
		>
			<CloudUpload size={26} class="text-primary" />
			<p class="mt-2 text-sm font-semibold text-primary">Unggah file</p>
			<p class="text-xs text-neutral-500">Unggah file pdf hasil alat pemeriksaan ke sini</p>
			<button
				type="button"
				onclick={() => input.click()}
				class="mt-4 min-h-9 cursor-pointer rounded-lg border border-[#e8e8e8] px-3.5 text-xs font-semibold text-neutral-500 transition hover:border-primary hover:text-primary active:scale-95"
			>
				Upload
			</button>
		</div>
	{/if}

	<FieldError errors={message ? [message] : error} />
</div>
