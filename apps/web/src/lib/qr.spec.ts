import { expect, it } from 'vitest';
import { parseSpecimenQr } from './qr.ts';

it('reads API and legacy specimen labels without accepting URLs', () => {
	expect(parseSpecimenQr('SW-123ABC')).toBe('SW-123ABC');
	expect(parseSpecimenQr('SIGAP-TB:PG-123ABC')).toBe('PG-123ABC');
	expect(parseSpecimenQr('https://example.org/PG-123ABC')).toBeNull();
	expect(parseSpecimenQr('../auth/me')).toBeNull();
});
