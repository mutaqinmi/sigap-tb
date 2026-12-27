import type { Component } from 'svelte';
import {
	CalendarDays,
	CircleUser,
	History,
	House,
	MessageSquareText,
	Pill,
	QrCode,
	TestTube,
	Users
} from '@lucide/svelte';
import type { Role } from '#lib/roles.ts';

export type NavItem = {
	slug: string;
	label: string;
	icon: Component<{ size?: number }>;
	// Rendered as a raised round button on the mobile bottom bar
	featured?: boolean;
};

const home: NavItem = { slug: 'beranda', label: 'Beranda', icon: House };
const profile: NavItem = { slug: 'profil', label: 'Profil', icon: CircleUser };

export const NAVIGATION: Record<Role, NavItem[]> = {
	laboran: [
		home,
		{ slug: 'sampel', label: 'Sampel', icon: TestTube },
		{ slug: 'pindai', label: 'Pindai', icon: QrCode, featured: true },
		{ slug: 'riwayat', label: 'Riwayat', icon: History },
		profile
	],
	programer_tb: [
		home,
		{ slug: 'jadwal', label: 'Jadwal', icon: CalendarDays },
		{ slug: 'pasien', label: 'Pasien', icon: Users },
		{ slug: 'keluhan', label: 'Keluhan', icon: MessageSquareText },
		profile
	],
	pasien: [
		home,
		{ slug: 'jadwal', label: 'Jadwal', icon: CalendarDays },
		{ slug: 'obat', label: 'Obat', icon: Pill },
		profile
	],
	// No design yet: the companion only gets the home screen and their profile
	pendamping: [home, profile]
};
