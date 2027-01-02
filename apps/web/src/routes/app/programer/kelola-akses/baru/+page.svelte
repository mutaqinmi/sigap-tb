<script lang="ts">
	import { onMount, untrack } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { superForm } from 'sveltekit-superforms';
	import { zod4 } from 'sveltekit-superforms/adapters';
	import BottomBar from '#lib/components/BottomBar.svelte';
	import Button from '#lib/components/Button.svelte';
	import NewPassword from '#lib/components/staff/NewPassword.svelte';
	import TextField from '#lib/components/TextField.svelte';
	import DraftNotice from '#lib/components/DraftNotice.svelte';
	import LeaveGuard from '#lib/components/LeaveGuard.svelte';
	import Panel from '#lib/components/patient/Panel.svelte';
	import PageHeader from '#lib/components/staff/PageHeader.svelte';
	import { dropDraft, readDraft, saveDraft } from '#lib/drafts.ts';
	import { laboranSchema } from '#lib/schemas/account.ts';
	import type { PageProps } from './$types';

	let { data }: PageProps = $props();

	let restored = $state(false);
	let sent = false;

	const initial = untrack(() => ({ ...data.form.data }));
	const draftKey = untrack(() => `${data.user.username}:laboran`);

	const { form, errors, message, submitting, enhance } = superForm(
		untrack(() => data.form),
		{
			validators: zod4(laboranSchema),
			resetForm: false,
			onResult({ result }) {
				if (result.type !== 'success') return;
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

<svelte:head><title>Akun Laboran Baru · Sigap-TB</title></svelte:head>

<div class="mx-auto flex min-h-[calc(100dvh-3rem)] max-w-md flex-col md:max-w-xl">
	<PageHeader title="Laboran Baru" back={`${resolve('/app/programer/kelola-akses')}?tab=laboran`} />

	{#if restored}
		<DraftNotice onremove={clear} />
	{/if}

	<form method="POST" novalidate use:enhance class="mt-4 flex flex-1 flex-col">
		<div class="pb-6">
			<Panel title="Input Akun Laboran">
				<div class="grid gap-4 p-0.5">
					<TextField
						label="Nama Lengkap"
						name="name"
						maxlength={100}
						autocomplete="off"
						error={$errors.name}
						bind:value={$form.name}
					/>
					<TextField
						label="Username"
						name="username"
						maxlength={20}
						autocomplete="off"
						autocapitalize="none"
						error={$errors.username}
						bind:value={$form.username}
					/>
					<TextField
						label="Email"
						name="email"
						type="email"
						maxlength={100}
						autocomplete="off"
						error={$errors.email}
						bind:value={$form.email}
					/>
				</div>
			</Panel>
		</div>

		<BottomBar>
			<Button type="submit" disabled={$submitting}>Buat Akun</Button>
		</BottomBar>
	</form>
</div>

<NewPassword
	password={$message?.password ?? ''}
	name={$message?.name ?? ''}
	ondone={() =>
		// eslint-disable-next-line svelte/no-navigation-without-resolve -- the path comes from resolve()
		goto(`${resolve('/app/programer/kelola-akses')}?tab=laboran`, { replace: true })}
/>

<LeaveGuard
	active={() => !sent && dirty()}
	onsave={() => saveDraft(draftKey, { ...$form })}
	ondiscard={() => dropDraft(draftKey)}
/>
