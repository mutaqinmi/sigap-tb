import { describe, expect, it } from 'vitest';
import { profileView } from './profileView.ts';

const labels = (username: string) => profileView(username)?.rows.map((row) => row.label);

describe('profileView', () => {
	it('shows identity numbers to the patient only', () => {
		expect(labels('pasien')).toContain('NIK');
		for (const username of ['laboran', 'programertb']) {
			expect(labels(username)).not.toContain('NIK');
		}
	});

	it('gives each role its own menu', () => {
		expect(profileView('laboran')?.links).toEqual(['password']);
		expect(profileView('programertb')?.links).toEqual(['access', 'password']);
		expect(profileView('pasien')?.links).toEqual(['health', 'password']);
	});

	it('hides the password menu from a companion', () => {
		expect(profileView('pasien', true)?.links).toEqual(['health']);
	});

	it('returns nothing for an unknown user', () => {
		expect(profileView('tidak-ada')).toBeNull();
	});
});
