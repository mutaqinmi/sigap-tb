<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { resolve } from '$app/paths';
	import { superForm } from 'sveltekit-superforms';
	import { zod4 } from 'sveltekit-superforms/adapters';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import FieldSelect from '#lib/components/FieldSelect.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { medicationSchema, MEDICINES, TABLETS } from '#lib/schemas/medication.ts';
	import type { PageProps } from './$types';

	const medicines = MEDICINES.map((value) => ({ value, label: value }));
	const tablets = TABLETS.map((value) => ({ value, label: `${value} tablet` }));

	let { data }: PageProps = $props();

	let restored = $state(false);
	let sent = false;

	const initial = untrack(() => ({ ...data.form.data }));
	const draftKey = untrack(() => `${data.user.username}:medicine:${data.patient.code}`);

	const { form, errors, submitting, enhance } = superForm(
		untrack(() => data.form),
		{
			validators: zod4(medicationSchema),
			resetForm: false,
			onResult({ result }) {
				if (result.type !== 'redirect') return;
				sent = true;
				dropDraft(draftKey);
			}
		}
	);

	const dirty = () =>
		Object.entries($form).some(([name, value]) => value !== initial[name as keyof typeof initial]);

	onMount(() => {
		const draft = readDraft<typeof $form>(draftKey);
		if (!draft) return;
		$form = { ...draft };
		restored = true;
	});

	function clear() {
		dropDraft(draftKey);
		$form = { ...initial };
		$errors = {};
		restored = false;
	}
</script>

<svelte:head><title>Tambah Obat · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
	<PageHeader
		title="Tambah Obat"
		back={`${resolve('/app/programer/pasien/[code]', { code: data.patient.code })}?tab=obat`}
	/>

	{#if restored}
		<DraftNotice onremove={clear} />
	{/if}

	<p class="mt-4 text-sm break-words text-muted">
		Untuk <strong class="text-ink">{data.patient.name}</strong> · ID {data.patient.code}
	</p>

	<form method="POST" novalidate use:enhance class="mt-3 flex flex-1 flex-col">
		<div class="pb-6">
			<Panel title="Input Obat">
				<div class="grid gap-4 p-0.5">
					<FieldSelect
						label="Nama Obat"
						name="name"
						options={medicines}
						error={$errors.name}
						bind:value={$form.name}
					/>
					<FieldSelect
						label="Jumlah per Minum"
						name="tablets"
						options={tablets}
						error={$errors.tablets}
						bind:value={$form.tablets}
					/>
					<DateField
						label="Jam Minum"
						name="time"
						type="time"
						placeholder="00 : 00"
						error={$errors.time}
						bind:value={$form.time}
					/>
				</div>
			</Panel>
		</div>

		<BottomBar>
			<Button type="submit" disabled={$submitting}>Simpan</Button>
		</BottomBar>
	</form>
</div>

<LeaveGuard
	active={() => !sent && dirty()}
	onsave={() => saveDraft(draftKey, { ...$form })}
	ondiscard={() => dropDraft(draftKey)}
/>
