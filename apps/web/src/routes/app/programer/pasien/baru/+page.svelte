<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { resolve } from '$app/paths';
	import { goto } from '$app/navigation';
	import { isAxiosError } from 'axios';
	import { useRegister } from '#lib/queries/mutations.ts';
	import { superForm, defaults, setError } from 'sveltekit-superforms';
	import { zod4Client } from 'sveltekit-superforms/adapters';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import DateField from '#lib/components/DateField.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import FieldError from '#lib/components/FieldError.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { patientSchema, SEXES } from '#lib/schemas/patient.ts';
	import type { PageProps } from './$types';

	const caption = 'text-xs font-semibold uppercase text-muted';
	const box =
		'mt-1.5 h-12 w-full rounded-field border bg-white px-3.5 text-sm font-medium normal-case text-ink focus:border-primary focus:outline-none';

	let { data }: PageProps = $props();

	let restored = $state(false);
	let sent = false;

	const today = new Intl.DateTimeFormat('sv-SE', {
		dateStyle: 'short',
		timeZone: 'Asia/Jakarta'
	}).format(Date.now());
	const initialForm = defaults(
		{ nik: '', name: '', birthDate: '', sex: '', email: '', phone: '' },
		zod4Client(patientSchema)
	);
	const initial = { ...initialForm.data };
	const register = useRegister();
	const draftKey = untrack(() => `${data.user.username}:patient`);

	const { form, errors, submitting, enhance } = superForm(initialForm, {
		SPA: true,
		validators: zod4Client(patientSchema),
		resetForm: false,
		async onUpdate({ form }) {
			if (!form.valid) return;
			const { nik, name, sex, birthDate, phone, email } = form.data;
			if (birthDate > today) {
				setError(form, 'birthDate', 'Tanggal lahir tidak boleh di masa depan.');
				return;
			}
			try {
				const id = await register.mutateAsync({
					national_id: nik,
					name,
					gender: sex === 'Laki-laki' ? 'L' : 'P',
					date_of_birth: birthDate,
					phone_number: phone || null,
					email: email || null
				});
				sent = true;
				dropDraft(draftKey);
				// eslint-disable-next-line svelte/no-navigation-without-resolve -- Only the query string follows the resolved route.
				await goto(`${resolve('/app/programer/pasien/[code]', { code: id })}?baru=1`);
			} catch (e) {
				if (isAxiosError(e) && e.response?.status === 409)
					setError(form, 'nik', 'Identitas sudah terdaftar.');
				else setError(form, 'name', 'Pasien gagal didaftarkan. Periksa data pasien.');
			}
		}
	});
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

<svelte:head><title>Pasien Baru · Sigap-TB</title></svelte:head>

{#snippet field(
	name: 'nik' | 'name' | 'phone' | 'email',
	label: string,
	type: string,
	placeholder: string,
	maxlength: number,
	inputmode?: 'numeric'
)}
	<label class={caption}>
		{label}
		<input
			{name}
			{type}
			{placeholder}
			{maxlength}
			{inputmode}
			autocomplete="off"
			bind:value={$form[name]}
			aria-invalid={$errors[name] ? 'true' : undefined}
			class={[box, $errors[name] ? 'border-red-600' : 'border-line']}
		/>
		<FieldError errors={$errors[name]} />
	</label>
{/snippet}

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl lg:max-w-2xl">
	<PageHeader title="Pasien Baru" back={resolve('/app/programer/pasien')} />

	{#if restored}
		<DraftNotice onremove={clear} />
	{/if}

	<form method="POST" novalidate use:enhance class="mt-4 flex flex-1 flex-col">
		<div class="pb-6">
			<Panel title="Input Data Pasien">
				<div class="grid gap-4 p-0.5">
					{@render field('nik', 'NIK', 'text', '16 angka NIK', 16, 'numeric')}
					{@render field('name', 'Nama Pasien', 'text', 'Nama lengkap', 100)}
					<fieldset>
						<legend class={caption}>Jenis Kelamin</legend>
						<div class="flex flex-wrap gap-x-5">
							{#each SEXES as option (option)}
								<label class="flex min-h-11 cursor-pointer items-center gap-2 text-sm">
									<input
										type="radio"
										name="sex"
										value={option}
										bind:group={$form.sex}
										class="size-4 accent-primary"
									/>
									{option}
								</label>
							{/each}
						</div>
						<FieldError errors={$errors.sex} />
					</fieldset>
					<DateField
						label="Tanggal Lahir"
						name="birthDate"
						type="date"
						max={today}
						placeholder="DD / MM / YYYY"
						error={$errors.birthDate}
						bind:value={$form.birthDate}
					/>
					{@render field('phone', 'No HP', 'tel', '+62', 16)}
					{@render field('email', 'Email', 'email', 'nama@gmail.com', 100)}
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
